"""Quantify candidate ball coverage and an optional goal-window ROI from saved rows."""

import itertools
import json
from pathlib import Path

import pandas as pd


def main():
    records = pd.read_csv("evidence/det_yolov8s_1280.csv")
    balls = records[(records.cls == 32) & (records.score >= 0.12)]
    frames = sorted(balls.frame.unique().tolist())
    counts = balls.groupby("frame").size()
    streak = max(
        [
            len(list(v))
            for _, v in itertools.groupby(enumerate(frames), lambda x: x[1] - x[0])
        ]
        + [0]
    )
    out = dict(
        sampled_frames=144,
        frames_with_candidates=len(frames),
        detections=len(balls),
        multi_candidate_frames=int((counts > 1).sum()),
        longest_consecutive_frames=streak,
        threshold=0.12,
        verified_identities=0,
    )
    Path("evidence/ball.json").write_text(json.dumps(out, indent=2))
    raw = pd.read_csv("outputs/v2_overhead/tracks.csv")
    in_window = raw.pitch_x.between(0.14, 0.86) & raw.pitch_y.between(0.25, 0.75)
    Path("evidence/roi.json").write_text(
        json.dumps(
            dict(
                clip="overhead",
                normalized_xy_limits=[0.14, 0.25, 0.86, 0.75],
                kept=int(in_window.sum()),
                total=len(raw),
                segments_before=raw.track_id.nunique(),
                segments_after=raw.loc[in_window, "track_id"].nunique(),
                scope="Post-association local window around both goals. Excludes genuine players outside this rectangle. Diagnostic only.",
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
