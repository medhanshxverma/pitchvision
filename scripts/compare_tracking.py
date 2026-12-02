"""Replay fixed YOLO detections through independent trackers on the same V1 excerpt."""

import csv
import json
import time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from ultralytics import YOLO
from ultralytics.engine.results import Boxes
from ultralytics.trackers.bot_sort import BOTSORT
from ultralytics.trackers.byte_tracker import BYTETracker
from ultralytics.utils import YAML, IterableSimpleNamespace
from ultralytics.utils.checks import check_yaml

from pitchvision.media import sha256

VIDEO = Path("outputs/demo_tracking/original.mp4")
OUT = Path("evidence")


def detect(model, size):
    path = OUT / f"det_{model}_{size}.csv"
    net = YOLO(f"models/{model}.pt")
    cap = cv2.VideoCapture(str(VIDEO))
    i = 0
    start = time.perf_counter()
    with path.open("w") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["frame", "x1", "y1", "x2", "y2", "score", "cls"])
        while True:
            ok, im = cap.read()
            if not ok:
                break
            res = net.predict(
                im,
                imgsz=size,
                conf=0.10,
                iou=0.65,
                max_det=100,
                classes=[0, 32],
                device="cpu",
                verbose=False,
            )[0]
            for row in res.boxes.data.cpu().tolist():
                writer.writerow([i, *row])
            i += 1
    cap.release()
    return time.perf_counter() - start


def trial(name, model, size, det_seconds, kind, params, cutoff=0.12, stride=1):
    data = pd.read_csv(OUT / f"det_{model}_{size}.csv")
    data = data[(data.cls == 0) & (data.score >= cutoff)]
    groups = {k: g.iloc[:, 1:].to_numpy(np.float32) for k, g in data.groupby("frame")}
    cfg = YAML.load(check_yaml(kind + ".yaml"))
    cfg.update(params)
    tracker = (BOTSORT if kind == "botsort" else BYTETracker)(
        IterableSimpleNamespace(**cfg), frame_rate=30
    )
    cap = cv2.VideoCapture(str(VIDEO))
    rows = []
    i = 0
    t = time.perf_counter()
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if i % stride == 0:
            boxes = Boxes(groups.get(i, np.empty((0, 6), np.float32)), frame.shape[:2])
            for r in tracker.update(boxes, frame):
                rows.append([i, int(r[4]), *r[:4], r[5]])
        i += 1
    elapsed = time.perf_counter() - t
    cap.release()
    table = pd.DataFrame(
        rows, columns=["frame", "id", "x1", "y1", "x2", "y2", "confidence"]
    )
    table.to_csv(OUT / f"trial_{name}.csv", index=False)
    n = table.groupby("id").size()
    return dict(
        name=name,
        model=model,
        imgsz=size,
        tracker=kind,
        confidence=cutoff,
        stride=stride,
        params=params,
        segments=len(n),
        observations=len(table),
        median_length=float(n.median()),
        mean_length=float(n.mean()),
        short_fraction=float((n <= 3).mean()),
        frame_coverage=table.frame.nunique() / len(range(0, i, stride)),
        raw_candidates=sum(len(groups.get(f, ())) for f in range(0, i, stride)),
        detect_seconds=det_seconds,
        association_seconds=elapsed,
        sampled_frames=len(range(0, i, stride)),
        source_sha256=sha256(VIDEO),
    )


def main():
    OUT.mkdir(exist_ok=True)
    results = []
    for model, size in [("yolov8s", 1280), ("yolov8n", 1280), ("yolov8s", 640)]:
        seconds = detect(model, size)
        cases = [("default", "bytetrack", {}, 0.12, 1)]
        if model == "yolov8s" and size == 1280:
            cases += [
                ("motion", "botsort", {}, 0.12, 1),
                ("no_gmc", "botsort", {"gmc_method": "none"}, 0.12, 1),
                (
                    "motion_loose",
                    "botsort",
                    {"match_thresh": 0.9, "fuse_score": False},
                    0.12,
                    1,
                ),
                (
                    "loose",
                    "bytetrack",
                    {"match_thresh": 0.9, "fuse_score": False},
                    0.12,
                    1,
                ),
                ("buffer", "bytetrack", {"track_buffer": 60}, 0.12, 1),
                ("conf25", "bytetrack", {}, 0.25, 1),
                ("stride2", "bytetrack", {}, 0.12, 2),
            ]
        for label, kind, params, conf, stride in cases:
            r = trial(
                f"{model}_{size}_{label}",
                model,
                size,
                seconds,
                kind,
                params,
                conf,
                stride,
            )
            results.append(r)
            print(r["name"], r["segments"], r["observations"], flush=True)
            (OUT / "experiments.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
