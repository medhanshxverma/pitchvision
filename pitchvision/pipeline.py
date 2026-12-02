import csv
import os
import platform
import shutil
import tempfile
import time
from collections import defaultdict, deque
from functools import wraps
from pathlib import Path
from threading import Lock

import cv2
import numpy as np
import torch
import ultralytics
from ultralytics import YOLO

from .calibration import Calibration, ViewGuard
from .media import credit_video, ffmpeg, prepare, probe, sha256, verify
from .tracking import Jerseys, draw, ground

COLUMNS = "frame_id timestamp_seconds segment_id track_id team_id object_class confidence bbox_x1 bbox_y1 bbox_x2 bbox_y2 image_x image_y pitch_x pitch_y coordinate_system calibration_valid observed".split()


def grass_surface(frame):
    """Estimate the visible grass surface for spectator-camera footage, in image pixels."""
    height, width = frame.shape[:2]
    small = cv2.resize(frame, (240, max(8, round(height * 240 / width))))
    mask = cv2.inRange(cv2.cvtColor(small, cv2.COLOR_BGR2HSV),
                       (28, 38, 35), (89, 255, 255))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    field = np.zeros_like(mask)
    if contours:
        largest = max(contours, key=cv2.contourArea)
        if cv2.contourArea(largest) >= mask.size * 0.045:
            cv2.drawContours(field, [largest], -1, 255, cv2.FILLED)
            field = cv2.dilate(field, np.ones((3, 3), np.uint8))
    return cv2.resize(field, (width, height), interpolation=cv2.INTER_NEAREST)


def device_for(name):
    if name not in ("auto", "cpu", "mps", "cuda"):
        raise ValueError("Unsupported device")
    if name in ("auto", "cuda") and torch.cuda.is_available():
        return "cuda"
    if name in ("auto", "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


_analysis_lock = Lock()


def _one_tracker_at_a_time(fn):
    @wraps(fn)
    def run(*args, **kwargs):
        # Ultralytics shares track-ID counters across tracker objects in one process.
        with _analysis_lock:
            return fn(*args, **kwargs)

    return run


@_one_tracker_at_a_time
def analyze(
    source,
    output,
    *,
    model="models/yolov8n.pt",
    tracker="bytetrack.yaml",
    device="cpu",
    start=0.0,
    duration=12.0,
    width=1280,
    fps=12.0,
    stride=1,
    imgsz=960,
    conf=0.12,
    iou=0.65,
    max_det=100,
    calibration=None,
    roi=None,
    jerseys=None,
    tiled=False,
    grass_filter=False,
    overlays=("boxes", "ids", "trails", "clock"),
    progress=None,
    title=None,
    credit=None,
    speed_limit=12.0,
    smooth_window=5,
    activity_limits=(0.5, 2, 4, 6),
    reverse_attack=False,
):
    """Write into a staging directory so a failed analysis is never selectable."""
    source = Path(source)
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")
    if (
        stride < 1
        or not 0 < conf <= 1
        or not 0 < iou <= 1
        or imgsz < 32
        or max_det < 1
        or speed_limit <= 0
        or smooth_window < 1
        or len(activity_limits) != 4
        or any(a >= b for a, b in zip((0, *activity_limits), activity_limits))
    ):
        raise ValueError("Invalid inference or movement settings")
    if tracker not in ("bytetrack.yaml", "botsort.yaml","configs/botsort_motion.yaml"):
        raise ValueError("Unsupported tracker")
    polygon = np.array(roi, np.float32) if roi else None
    if polygon is not None and (
        polygon.ndim != 2
        or polygon.shape[1] != 2
        or len(polygon) < 3
        or not np.isfinite(polygon).all()
    ):
        raise ValueError("ROI requires three or more pixel-coordinate pairs")
    output.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=output.parent, prefix=".pending-"))
    cap = writer = None
    try:
        started = time.perf_counter()
        source_hash = sha256(source)
        info = prepare(source, work / "original.mp4", start, duration, width, fps)
        w, h = info["width"], info["height"]
        cal = Calibration(calibration, (w, h)) if calibration else None
        if cal and (
            calibration["source_sha256"] != source_hash
            or abs(calibration["start"] - start) > 0.00001
        ):
            raise ValueError("Calibration belongs to another source or segment start")
        cap = cv2.VideoCapture(str(work / "original.mp4"))
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        writer = cv2.VideoWriter(
            str(work / "overlay.avi"),
            cv2.VideoWriter_fourcc(*"MJPG"),
            fps / stride,
            (w, h),
        )
        if not cap.isOpened() or not writer.isOpened():
            raise OSError("Cannot initialize video codec")
        selected = device_for(device)
        threads = min(4, len(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else os.cpu_count() or 1)
        torch.set_num_threads(threads)
        cv2.setNumThreads(1)
        net = YOLO(model)
        kits = Jerseys(jerseys)
        from .tiled import TiledTracker

        if tiled and tracker != "bytetrack.yaml":
            raise ValueError("Tiled inference uses ByteTrack")
        tiles = TiledTracker(net, fps / stride) if tiled else None
        options = dict(
            imgsz=imgsz,
            conf=conf,
            iou=iou,
            max_det=max_det,
            classes=[0],
            device=selected,
            verbose=False,
        )
        trails = defaultdict(lambda: deque(maxlen=18))
        last = {}
        previous = None
        guard = None
        frame_id = processed = rows = segment = 0
        invalidated = None
        peak = -1
        cut_frames = []
        counts = []
        infer_time = 0.0
        with (work / "tracks.csv").open("w", newline="") as handle:
            table = csv.writer(handle, lineterminator="\n")
            table.writerow(COLUMNS)
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                idx = frame_id
                frame_id += 1
                if idx % stride:
                    continue
                t = idx / fps
                thumb = cv2.resize(frame, (80, 45))
                cut = (
                    previous is not None and np.mean(cv2.absdiff(thumb, previous)) > 55
                )
                previous = thumb
                if cut:
                    segment += 1
                    cut_frames.append(idx)
                    if tiles:
                        tiles.state.reset()
                    for state in getattr(net.predictor, "trackers", []):
                        state.reset()
                    kits = Jerseys(jerseys)
                    trails.clear()
                    last.clear()
                if cal and idx == 0:
                    guard = ViewGuard(frame)
                if (
                    cal
                    and invalidated is None
                    and (cut or idx > 0 and not guard.stable(frame))
                ):
                    invalidated = idx
                clock = time.perf_counter()
                if tiles:
                    detections = tiles.track(frame, options)
                else:
                    boxes = net.track(frame, tracker=tracker, persist=True, **options)[
                        0
                    ].boxes
                    detections = (
                        []
                        if boxes.id is None
                        else list(
                            zip(
                                boxes.xyxy.cpu().numpy(),
                                boxes.id.int().cpu().tolist(),
                                boxes.conf.cpu().tolist(),
                            )
                        )
                    )
                # Ultralytics chooses its own thread pool during lazy predictor setup.
                if processed == 0 and selected == "cpu":
                    torch.set_num_threads(threads)
                infer_time += time.perf_counter() - clock
                canvas = frame.copy()
                n = 0
                surface = grass_surface(frame) if grass_filter else None
                for box, track, score in detections:
                    x, y = ground(box)
                    if (
                        polygon is not None
                        and cv2.pointPolygonTest(polygon, (x, y), False) < 0
                    ):
                        continue
                    if surface is not None and not surface[min(h-1,max(0,int(y))), min(w-1,max(0,int(x)))]:
                        continue
                    mapped = cal.map((x, y)) if cal and invalidated is None else None
                    label = kits.label(track, frame, box)
                    table.writerow(
                        [
                            idx,
                            t,
                            segment,
                            track,
                            label,
                            "person",
                            score,
                            *map(float, box),
                            x,
                            y,
                            *(mapped or ("", "")),
                            cal.unit if mapped else "px",
                            bool(mapped),
                            True,
                        ]
                    )
                    if last.get(track) != idx - stride:
                        trails[track].clear()
                    trails[track].append((int(x), int(y)))
                    last[track] = idx
                    draw(
                        canvas, box, track, label, list(trails[track]), score, overlays
                    )
                    n += 1
                if "clock" in overlays:
                    cv2.rectangle(canvas, (6, 7), (214, 35), (20, 35, 29), -1)
                    cv2.putText(
                        canvas,
                        f"{t:05.2f}s   {n} tracks",
                        (14, 27),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.56,
                        (222, 244, 230),
                        1,
                        cv2.LINE_AA,
                    )
                writer.write(canvas)
                processed += 1
                rows += n
                counts.append(n)
                if n > peak:
                    cv2.imwrite(str(work / "preview.jpg"), canvas)
                    peak = n
                if progress:
                    progress(min(0.98, frame_id / max(1, total)))
        cap.release()
        writer.release()
        if not processed or total > 0 and abs(frame_id - total) > 1:
            raise IOError("Video ended early or is empty")
        ffmpeg(
            [
                "-i",
                work / "overlay.avi",
                "-an",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "20",
                "-movflags",
                "+faststart",
                work / "annotated.mp4",
            ]
        )
        (work / "overlay.avi").unlink()
        credit_video(work / "original.mp4", credit)
        credit_video(work / "annotated.mp4", credit)
        encoded = verify(work / "annotated.mp4")
        if abs(encoded["duration"] - processed * stride / fps) > 0.1:
            raise IOError("Export duration mismatch")
        weight_path = Path(getattr(net, "ckpt_path", model) or model)
        meta = dict(
            title=title or source.stem,
            kind="real",
            source=source.name,
            source_sha256=source_hash,
            source_metadata=probe(source),
            source_start_seconds=start,
            prepared=info,
            frames_analyzed=processed,
            observations=rows,
            counts=counts,
            cut_frames=cut_frames,
            stride=stride,
            model=Path(model).name,
            model_sha256=sha256(weight_path),
            tracker=tracker,
            device=selected,
            requested_device=device,
            tiled=tiled,
            grass_filter=grass_filter,
            imgsz=imgsz,
            confidence=conf,
            iou=iou,
            max_det=max_det,
            roi=roi,
            jerseys=jerseys,
            calibration=calibration,
            fit_rmse_px=cal.fit_rmse_px if cal else None,
            calibration_invalid_from=invalidated,
            credit=credit,
            overlays=list(overlays),
            speed_limit=speed_limit,
            smooth_window=smooth_window,
            activity_limits=list(activity_limits),
            reverse_attack=reverse_attack,
            inference_seconds=infer_time,
            host=dict(
                platform=platform.platform(),
                architecture=platform.machine(),
                cpu_threads=torch.get_num_threads(),
                python=platform.python_version(),
                torch=str(torch.__version__),
                opencv=cv2.__version__,
                ultralytics=ultralytics.__version__,
            ),
        )
        from .report import finish

        finish(work, meta, started)
        work.rename(output)
        if progress:
            progress(1.0)
        return output
    finally:
        if cap is not None:
            cap.release()
        if writer is not None:
            writer.release()
        shutil.rmtree(work, ignore_errors=True)
