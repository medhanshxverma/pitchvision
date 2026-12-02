"""Project a stable camera view into the coordinate system of marked landmarks."""

import cv2
import numpy as np


class Calibration:
    def __init__(self, spec, frame_size):
        if tuple(spec["image_size"]) != tuple(frame_size):
            raise ValueError("Calibration resolution differs from video")
        src, dst = (
            np.asarray(spec[k], dtype=float) for k in ("image_points", "pitch_points")
        )
        self.bounds = np.asarray(spec["bounds"], dtype=float)
        self.unit = spec["unit"]
        if (
            self.unit not in ("m", "normalized")
            or self.bounds.shape != (2,)
            or not np.all(np.isfinite(self.bounds) & (self.bounds > 0))
        ):
            raise ValueError("Invalid calibration units or bounds")
        if self.unit == "m" and not spec.get("dimension_source", "").strip():
            raise ValueError(
                "Document the measured dimensions or surveyed landmark positions"
            )
        if src.shape != dst.shape or src.ndim != 2 or src.shape[1] != 2 or len(src) < 4:
            raise ValueError("Provide four or more matching landmark pairs")
        for points, limit in ((src, frame_size), (dst, self.bounds)):
            if (
                not np.isfinite(points).all()
                or np.any(points < 0)
                or np.any(points > limit)
                or len(np.unique(points, axis=0)) != len(points)
                or np.linalg.matrix_rank(points - points.mean(0)) < 2
            ):
                raise ValueError("Invalid landmark coordinates")
        self.matrix, _ = cv2.findHomography(src, dst, 0)
        if (
            self.matrix is None
            or not np.isfinite(self.matrix).all()
            or np.linalg.matrix_rank(self.matrix) < 3
        ):
            raise ValueError("Degenerate homography")
        reproj = cv2.perspectiveTransform(
            dst.reshape(-1, 1, 2), np.linalg.inv(self.matrix)
        ).reshape(-1, 2)
        self.fit_rmse_px = float(np.sqrt(np.mean(np.sum((reproj - src) ** 2, axis=1))))
        if self.fit_rmse_px > 5:
            raise ValueError("Landmark fit exceeds 5 px RMS")
        self.spec = spec

    def map(self, point):
        v = self.matrix @ [*point, 1]
        if abs(v[2]) < 1e-9:
            return None
        xy = v[:2] / v[2]
        return tuple(xy) if np.all((xy >= 0) & (xy <= self.bounds)) else None


class ViewGuard:
    """Compare against the first calibrated frame. Fail closed on weak evidence."""

    def __init__(self, frame):
        self.reference = self.gray(frame)
        self.points = cv2.goodFeaturesToTrack(self.reference, 250, 0.015, 8)

    @staticmethod
    def gray(frame):
        return cv2.cvtColor(cv2.resize(frame, (480, 270)), cv2.COLOR_BGR2GRAY)

    def stable(self, frame):
        if self.points is None or len(self.points) < 12:
            return False
        current = self.gray(frame)
        next_points, status, _ = cv2.calcOpticalFlowPyrLK(
            self.reference, current, self.points, None
        )
        if next_points is None:
            return False
        valid = status.ravel().astype(bool)
        if valid.sum() < 12:
            return False
        src = self.points[valid]
        dst = next_points[valid]
        mat, mask = cv2.estimateAffinePartial2D(
            src, dst, method=cv2.RANSAC, ransacReprojThreshold=1.5
        )
        if mat is None or mask.sum() < 12 or mask.mean() < 0.55:
            return False
        corners = np.float32([[0, 0], [479, 0], [0, 269], [479, 269]])
        moved = corners @ mat[:, :2].T + mat[:, 2]
        return bool(np.max(np.linalg.norm(moved - corners, axis=1)) <= 2.5)
