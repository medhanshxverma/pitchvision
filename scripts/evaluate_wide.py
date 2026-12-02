"""Compare tracked box centers to a small independent visual point annotation."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

# Coordinates read in a 768 x 270 crop before examining either tracker output.
LABELS = {
    0: [
        (347, 72),
        (260, 124),
        (290, 128),
        (491, 126),
        (531, 150),
        (537, 162),
        (553, 153),
        (660, 142),
        (361, 198),
    ],
    4: [
        (347, 76),
        (259, 124),
        (293, 131),
        (485, 127),
        (532, 151),
        (533, 160),
        (520, 173),
        (659, 145),
        (359, 198),
    ],
    8: [
        (343, 79),
        (254, 127),
        (294, 134),
        (477, 129),
        (533, 155),
        (511, 164),
        (494, 176),
        (656, 146),
        (356, 197),
    ],
}


def run_control():
    from pitchvision.pipeline import analyze
    from scripts.process_v2 import RECIPES

    settings = dict(
        RECIPES[2][-1],
        tiled=False,
        conf=0.12,
        iou=0.65,
        device="cpu",
        model="models/yolov8n.pt",
    )
    dest = Path("local_runs/wide_ablation")
    dest.parent.mkdir(exist_ok=True)
    if not dest.exists():
        analyze(Path("data/footage/raw/overhead.webm"), dest, **settings)


def main():
    points = [(f, x + 256, y + 140) for f, ps in LABELS.items() for x, y in ps]
    annotations = pd.DataFrame(points, columns=["frame", "cx", "cy"])
    annotations.to_csv("data/annotations/manual/overhead_v2_points.csv", index=False)
    counts = {}
    for name, folder in [
        ("full", "local_runs/wide_ablation"),
        ("tiled", "outputs/v2_overhead"),
    ]:
        raw = pd.read_csv(Path(folder) / "tracks.csv")
        true = pred = 0
        for f in LABELS:
            box = raw[raw.frame_id == f]
            xy = np.stack(
                [(box.bbox_x1 + box.bbox_x2) / 2, (box.bbox_y1 + box.bbox_y2) / 2],
                axis=1,
            )
            xy = xy[
                (xy[:, 0] >= 256)
                & (xy[:, 0] < 1024)
                & (xy[:, 1] >= 140)
                & (xy[:, 1] < 410)
            ]
            ref = annotations[annotations.frame == f][["cx", "cy"]]
            d = cdist(ref, xy)
            a, b = linear_sum_assignment(np.where(d <= 12, d, 1e5))
            true += int((d[a, b] <= 12).sum())
            pred += len(xy)
        m = json.loads((Path(folder) / "metadata.json").read_text())
        counts[name] = dict(
            matches=true,
            proposed=pred,
            labeled=len(points),
            **{
                k: m[k]
                for k in [
                    "observations",
                    "frames_analyzed",
                    "track_segments",
                    "inference_seconds",
                    "processing_seconds",
                    "effective_fps",
                    "tiled",
                ]
            },
        )
    Path("evidence/wide_angle.json").write_text(
        json.dumps(
            dict(
                roi_xywh=[256, 140, 768, 270],
                radius_px=12,
                frames=list(LABELS),
                method="Visually marked person centers on three prepared frames before reading predictions. AI-assisted, no independent reviewer. One-to-one thresholded center matches of confirmed tracks; no box or identity ground truth.",
                results=counts,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    run_control()
    main()
