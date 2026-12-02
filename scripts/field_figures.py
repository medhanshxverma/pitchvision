"""Build annotated zooms from actual predictions and the TeamTrack reference table."""

from pathlib import Path
import json
import cv2
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment


def generate(key, frame):
    folder = Path("outputs") / ("field_" + key)
    meta = json.loads((folder / "metadata.json").read_text())
    obs = pd.read_csv(folder / "tracks.csv")
    obs = obs[obs.frame_id == frame]
    gt = pd.read_csv("data/teamtrack/" + key + ".gt.txt", header=None)
    gt = gt[(gt[0] == frame + 1) & (gt[1] < 22)]
    cap = cv2.VideoCapture(str(folder / "original.mp4"))
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
    ok, img = cap.read()
    cap.release()
    assert ok
    h, w = img.shape[:2]
    scale = np.array([w / 6500, h / 1000, w / 6500, h / 1000])
    ref = gt[[2, 3, 4, 5]].to_numpy() * scale
    ref[:, 2:] += ref[:, :2]
    pred = obs[["bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2"]].to_numpy()
    height = min(h, 340)
    width = min(w, 800)
    # Center on the densest 800-pixel strip of reference boxes in this frame.
    x0 = max(
        range(0, w - width + 1, 20),
        key=lambda x: sum(x <= p[0] <= x + width for p in ref),
    )
    region = [p for p in ref if x0 <= p[0] <= x0 + width]
    y0 = int(np.clip(np.median([p[1] for p in region]) - height / 2, 0, h - height))
    for boxes, clr in [(ref, (75, 245, 207)), (pred, (238, 144, 255))]:
        for x1, y1, x2, y2 in boxes.astype(int):
            cv2.rectangle(img, (x1, y1), (x2, y2), clr, 1 if boxes is ref else 2)
    dest = Path("web/data") / (key + "-reference.jpg")
    cv2.imwrite(str(dest), img[y0 : y0 + height, x0 : x0 + width])
    return dict(
        key=key,
        frame=frame,
        time=frame / meta["prepared"]["fps"],
        reference=len(ref),
        predicted=len(pred),
        crop=[x0, y0, width, height],
    )


if __name__ == "__main__":
    cases = [
        generate(key, 250)
        for key in ["teamside", "teamlate"]
        if (Path("outputs") / ("field_" + key) / "metadata.json").exists()
    ]
    Path("evidence/field_examples.json").write_text(json.dumps(cases, indent=2))
    Path("web/data/field-examples.js").write_text(
        "window.PV_EXAMPLES=" + json.dumps(cases) + ";"
    )
