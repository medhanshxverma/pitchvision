"""Screen camera motion at 2 Hz; these image proxies do not label player actions."""

import subprocess
from pathlib import Path

import cv2
import numpy as np
import pandas as pd


def screen(path):
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "2",
            "-i",
            str(path),
            "-an",
            "-vf",
            "fps=2,scale=320:180",
            "-pix_fmt",
            "bgr24",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=subprocess.PIPE,
    )
    previous = None
    movement = []
    blur = []
    cuts = []
    i = 0
    while True:
        payload = proc.stdout.read(320 * 180 * 3)
        if not payload:
            break
        if len(payload) != 320 * 180 * 3:
            raise IOError("Incomplete screening frame")
        frame = np.frombuffer(payload, np.uint8).reshape(180, 320, 3)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blur.append(cv2.Laplacian(gray, cv2.CV_64F).var())
        if previous is not None:
            points = cv2.goodFeaturesToTrack(previous, 120, 0.02, 5)
            if np.mean(cv2.absdiff(previous, gray)) > 45:
                cuts.append(i / 2)
            if points is not None and len(points) >= 6:
                dst, status, _ = cv2.calcOpticalFlowPyrLK(previous, gray, points, None)
                if dst is not None and status.sum() >= 6:
                    good = status.ravel().astype(bool)
                    mat, mask = cv2.estimateAffinePartial2D(
                        points[good], dst[good], method=cv2.RANSAC
                    )
                    if mat is not None and mask.sum() >= 6:
                        corners = np.float32([[0, 0], [319, 0], [0, 179], [319, 179]])
                        movement.append(
                            np.median(
                                np.linalg.norm(
                                    corners @ mat[:, :2].T + mat[:, 2] - corners, axis=1
                                )
                            )
                        )
        i += 1
        previous = gray
    if proc.wait() != 0 or not i:
        raise IOError(path)
    return dict(
        source=path.stem,
        samples=i,
        interval_s=0.5,
        median_laplacian_variance=np.median(blur),
        median_camera_shift_px_320=np.median(movement) if movement else None,
        estimated_transforms=len(movement),
        candidate_edit_times_s=" ".join(map(str, cuts)),
    )


if __name__ == "__main__":
    cv2.setNumThreads(1)
    pd.DataFrame(
        [screen(p) for p in sorted(Path("data/footage/raw").glob("*"))]
    ).to_csv("docs/camera_screening.csv", index=False)
