"""Reproduce the packaged demo recipes, writing to a fresh destination."""

import argparse
import json
from pathlib import Path

from pitchvision.pipeline import analyze

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--destination", type=Path, required=True)
    p.add_argument(
        "--run",
        choices=["demo_tracking", "demo_tactical", "demo_challenging"],
        action="append",
    )
    args = p.parse_args()
    for name in args.run or ["demo_tracking", "demo_tactical", "demo_challenging"]:
        m = json.loads((Path("outputs") / name / "metadata.json").read_text())
        opts = {
            k: m[k]
            for k in [
                "title",
                "credit",
                "tracker",
                "imgsz",
                "iou",
                "max_det",
                "roi",
                "jerseys",
                "calibration",
                "overlays",
                "tiled",
                "smooth_window",
                "speed_limit",
                "activity_limits",
                "reverse_attack",
                "stride",
            ]
        }
        print(
            analyze(
                Path("data/footage/raw") / m["source"],
                args.destination / name,
                model=str(Path("models") / m["model"]),
                device="cpu",
                start=m["source_start_seconds"],
                width=m["prepared"]["width"],
                duration=m["prepared"]["duration"],
                fps=m["prepared"]["fps"],
                conf=m["confidence"],
                **opts,
            )
        )
