"""Deterministic metric fixture. Bypasses detection and tracking deliberately."""

import csv
import time
from pathlib import Path

from .pipeline import COLUMNS
from .report import finish


def generate(folder, frames=40):
    folder = Path(folder)
    folder.mkdir(exist_ok=False, parents=True)
    started = time.perf_counter()
    counts = []
    with (folder / "tracks.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(COLUMNS)
        for k in range(frames):
            count = 0
            for i, (x0, y, team) in enumerate(
                [
                    (20, 12, "A"),
                    (21, 20, "A"),
                    (28, 19, "A"),
                    (65, 25, "B"),
                    (70, 32, "B"),
                    (80, 45, "B"),
                ],
                1,
            ):
                if i == 2 and 10 <= k < 14:
                    continue
                x = x0 + (1 if team == "A" else -1) * 2 * k / 10
                writer.writerow(
                    [
                        k,
                        k / 10,
                        0,
                        i,
                        team,
                        "synthetic point",
                        1,
                        10 * x - 4,
                        10 * y - 12,
                        10 * x + 4,
                        10 * y,
                        10 * x,
                        10 * y,
                        x,
                        y,
                        "m",
                        True,
                        True,
                    ]
                )
                count += 1
            counts.append(count)
    meta = dict(
        title="Synthetic calibration fixture",
        kind="synthetic",
        source="known coordinates",
        prepared=dict(width=1050, height=680, fps=10, duration=frames / 10),
        stride=1,
        calibration=dict(
            unit="m", bounds=[105, 68], dimension_source="Exact synthetic dimensions"
        ),
        frames_analyzed=frames,
        counts=counts,
        observations=sum(counts),
        model="none",
        tracker="known IDs",
        calibration_invalid_from=None,
        credit="Deterministic test data. No video inference.",
    )
    finish(folder, meta, started)
    return folder
