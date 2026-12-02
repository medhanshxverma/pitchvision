"""Process all shipped CC clips from the pinned inputs. Never overwrite a completed run."""

import json
from pathlib import Path

from pitchvision.pipeline import analyze

RECIPES = [
    (
        "ground",
        "Footballers",
        "Ground-level training",
        "Ground-level training",
        dict(
            start=2,
            duration=12,
            width=1280,
            fps=12,
            imgsz=1280,
            model="models/yolov8s.pt",
            tracker="configs/botsort_motion.yaml",
        ),
    ),
    (
        "shooting",
        "shooting",
        "Behind the goal",
        "Goal-area action",
        dict(
            duration=14,
            width=1280,
            fps=10,
            imgsz=960,
            model="models/yolov8s.pt",
            jerseys=["EFEFEF", "242936"],
        ),
    ),
    (
        "overhead",
        "overhead",
        "Two-goal small-sided game",
        "Aerial match",
        dict(
            duration=14,
            width=1280,
            fps=8,
            imgsz=960,
            tiled=True,
            tracker="bytetrack.yaml",
            calibration=json.loads(Path("configs/goal_window.json").read_text()),
            jerseys=["CE453D", "2496C7"],
        ),
    ),
    (
        "practice",
        "practice",
        "Training on sand",
        "Ground-level training",
        dict(duration=15, width=960, fps=10, imgsz=960),
    ),
    (
        "stands",
        "stands",
        "From the stands",
        "Elevated match",
        dict(duration=48, width=640, fps=8, imgsz=960, jerseys=["E5E3DF", "283857"]),
    ),
    (
        "touch",
        "touch",
        "Courtyard football",
        "Small-sided game",
        dict(start=4, duration=16, width=960, fps=10, imgsz=960),
    ),
]


def main(destination=Path("outputs")):
    items = json.loads(Path("data/commons_manifest.json").read_text())
    for key, source, title, category, opts in RECIPES:
        dest = destination / ("v2_" + key)
        if (dest / "metadata.json").exists():
            continue
        m = next(i for i in items if i["id"] == source)
        credit = f"{m['title']} by {m['creator']}. {m['license']} {m['license_url']} | {m['source_url']} | Excerpt, resized, muted and annotated."
        settings = dict(
            model="models/yolov8n.pt",
            tracker="configs/botsort_motion.yaml",
            device="cpu",
            conf=0.12,
            iou=0.65,
        )
        settings.update(opts)
        analyze(
            Path("data/footage/raw") / m["original_filename"],
            dest,
            title=title,
            credit=credit,
            **settings,
        )
        print(
            key,
            json.loads((dest / "metadata.json").read_text())["observations"],
            flush=True,
        )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--destination", type=Path, default=Path("outputs"))
    main(parser.parse_args().destination)
