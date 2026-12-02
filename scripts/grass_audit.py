"""Replay the exact prepared stadium clips to retain pre-filter tracks and field-mask decisions."""

import csv
import json
from pathlib import Path
import cv2
import numpy as np
import pandas as pd
import torch
from ultralytics import YOLO
from pitchvision.pipeline import grass_surface
from pitchvision.tracking import ground


def audit(folder, dest):
    m = json.loads((folder / "metadata.json").read_text())
    model = YOLO("models/" + m["model"])
    expected = pd.read_csv(folder / "tracks.csv")
    prepared = folder / "original.mp4"
    cap = cv2.VideoCapture(str(prepared))
    prev = None
    seen = []
    segment = 0
    raw = kept = 0
    with dest.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            "frame_id segment_id track_id confidence x1 y1 x2 y2 retained".split()
        )
        for i in range(m["frames_analyzed"]):
            ok, img = cap.read()
            if not ok:
                raise ValueError("Unexpected end of prepared video")
            thumb = cv2.resize(img, (80, 45))
            if prev is not None and np.mean(cv2.absdiff(thumb, prev)) > 55:
                segment += 1
                for state in getattr(model.predictor, "trackers", []):
                    state.reset()
            prev = thumb
            boxes = model.track(
                img,
                tracker=m["tracker"],
                persist=True,
                classes=[0],
                device="cpu",
                imgsz=m["imgsz"],
                conf=m["confidence"],
                iou=m["iou"],
                max_det=m["max_det"],
                verbose=False,
            )[0].boxes
            if i == 0:
                torch.set_num_threads(3)
            if boxes.id is None:
                continue
            mask = grass_surface(img)
            h, w = mask.shape
            for box, track, score in zip(
                boxes.xyxy.cpu().tolist(),
                boxes.id.int().cpu().tolist(),
                boxes.conf.cpu().tolist(),
            ):
                x, y = ground(box)
                keep = bool(
                    mask[min(h - 1, max(0, int(y))), min(w - 1, max(0, int(x)))]
                )
                writer.writerow([i, segment, track, score, *box, int(keep)])
                raw += 1
                if keep:
                    kept += 1
                    seen.append([i, segment, track, *box])
    cap.release()
    cols = [
        "frame_id",
        "segment_id",
        "track_id",
        "bbox_x1",
        "bbox_y1",
        "bbox_x2",
        "bbox_y2",
    ]
    exact = len(expected) == kept and np.allclose(
        seen, expected[cols].to_numpy(), atol=0.02, rtol=0
    )
    return dict(
        clip=folder.name,
        raw=raw,
        retained=kept,
        rejected=raw - kept,
        stored=len(expected),
        replay_matches_stored=bool(exact),
    )


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    directory = Path("evidence/grass")
    directory.mkdir(parents=True, exist_ok=True)
    for s in json.loads(Path("data/field_manifest.json").read_text()):
        k = s["key"]
        folder = Path("outputs") / ("field_" + k)
        if (
            not s["options"].get("grass_filter")
            or (args.only and k not in args.only)
            or not (folder / "metadata.json").exists()
        ):
            continue
        summary = directory / (k + ".json")
        if summary.exists():
            continue
        row = audit(folder, directory / (k + ".csv"))
        summary.write_text(json.dumps(row, indent=2))
        print(row, flush=True)
    totals = [json.loads(p.read_text()) for p in sorted(directory.glob("*.json"))]
    Path("web/data/field-grass.js").write_text(
        "window.PV_GRASS=" + json.dumps(totals) + ";"
    )


if __name__ == "__main__":
    cv2.setNumThreads(1)
    main()
