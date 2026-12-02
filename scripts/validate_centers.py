"""One-frame center matching within 12 pixels at the 960 × 540 review scale."""

import json
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

if __name__ == "__main__":
    root = Path("outputs/demo_tactical")
    ref = pd.read_csv("data/annotations/manual/midfield_frame_000.csv").values
    frame = pd.read_csv(root / "tracks.csv").query("frame_id==0")
    centers = np.column_stack(
        [(frame.bbox_x1 + frame.bbox_x2) / 4, (frame.bbox_y1 + frame.bbox_y2) / 4]
    )
    centers = centers[(centers[:, 1] >= 7) & (centers[:, 1] <= 533)]
    dist = cdist(ref, centers)
    # Disallowed pairs cost more than every acceptable match combined.
    a, b = linear_sum_assignment(np.where(dist <= 12, dist, 10000))
    pairs = [(i, j) for i, j in zip(a, b) if dist[i, j] <= 12]
    count = len(pairs)
    result = dict(
        clip="demo_tactical",
        frame_id=0,
        reviewer="AI-assisted visual point annotation",
        review_size=[960, 540],
        annotated_centers=len(ref),
        track_centers=len(centers),
        tolerance_px=12,
        matched=count,
        unmatched_annotations=len(ref) - count,
        unmatched_tracks=len(centers) - count,
        point_precision=count / len(centers) if len(centers) else None,
        point_recall=count / len(ref),
    )
    Path("docs/point_validation.json").write_text(json.dumps(result, indent=2))
    cap = cv2.VideoCapture(str(root / "original.mp4"))
    ok, im = cap.read()
    cap.release()
    if not ok:
        raise ValueError("Cannot decode validation frame")
    im = cv2.resize(im, (960, 540))
    for x, y in ref:
        cv2.circle(im, (x, y), 9, (0, 230, 255), 1)
    for x, y in centers.astype(int):
        cv2.drawMarker(im, (x, y), (255, 220, 60), cv2.MARKER_CROSS, 11)
    for i, j in pairs:
        cv2.line(im, tuple(ref[i]), tuple(centers[j].astype(int)), (80, 255, 90), 1)
    cv2.imwrite("data/frames/validation/midfield_frame_000.jpg", im)
    print(json.dumps(result))
