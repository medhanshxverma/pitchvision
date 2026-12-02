"""Compare the same three frames across detector settings; counts measure yield."""

import argparse
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO

from pitchvision.media import probe

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("inputs", nargs="+", type=Path)
    a = p.parse_args()
    torch.set_num_threads(3)
    cv2.setNumThreads(1)
    nets = {name: YOLO(f"models/{name}.pt") for name in ("yolov8n", "yolov8s")}
    folder = Path("data/frames/samples")
    folder.mkdir(parents=True, exist_ok=True)
    for path in a.inputs:
        info = probe(path)
        rows = []
        cap = cv2.VideoCapture(str(path))
        for fraction in (0.12, 0.5, 0.8):
            second = fraction * info["duration"]
            cap.set(cv2.CAP_PROP_POS_MSEC, 1000 * second)
            ok, frame = cap.read()
            if not ok:
                payload = subprocess.check_output(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-ss",
                        str(second),
                        "-i",
                        str(path),
                        "-frames:v",
                        "1",
                        "-f",
                        "image2pipe",
                        "-c:v",
                        "png",
                        "-",
                    ]
                )
                frame = cv2.imdecode(np.frombuffer(payload, np.uint8), cv2.IMREAD_COLOR)
            ok = frame is not None
            if not ok:
                raise ValueError(path)
            h, w = frame.shape[:2]
            for name, size in [("yolov8n", 640), ("yolov8n", 1280), ("yolov8s", 1280)]:
                result = nets[name].predict(
                    frame,
                    imgsz=size,
                    conf=0.15,
                    classes=[0],
                    device="cpu",
                    verbose=False,
                )[0]
                b = result.boxes.xywh.cpu().numpy()
                rows.append(
                    dict(
                        time=round(second, 3),
                        model=name,
                        imgsz=size,
                        people=len(b),
                        median_box_height_fraction=float(np.median(b[:, 3]) / h)
                        if len(b)
                        else None,
                        laplacian_variance=float(
                            cv2.Laplacian(
                                cv2.resize(frame, (640, 360)), cv2.CV_64F
                            ).var()
                        ),
                    )
                )
                if name == "yolov8s" and fraction == 0.5:
                    cv2.imwrite(
                        str(folder / f"{path.stem}.jpg"),
                        cv2.resize(result.plot(labels=False), (960, 540)),
                    )
        cap.release()
        (folder / f"{path.stem}.json").write_text(json.dumps(rows, indent=2))
        print(path.stem, [r["people"] for r in rows], flush=True)
