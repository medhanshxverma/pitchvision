import argparse
import json
from pathlib import Path

from .pipeline import analyze


def main():
    parser = argparse.ArgumentParser(prog="pitchvision")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("analyze")
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    for name, default in [
        ("model", "models/yolov8n.pt"),
        ("tracker", "bytetrack.yaml"),
        ("device", "cpu"),
        ("title", None),
        ("credit", None),
    ]:
        p.add_argument("--" + name, default=default)
    for name, default in [
        ("fps", 12.0),
        ("width", 1280),
        ("duration", 12.0),
        ("start", 0.0),
        ("stride", 1),
        ("imgsz", 960),
        ("conf", 0.12),
        ("iou", 0.65),
        ("max-det", 100),
        ("speed-limit", 12.0),
        ("smooth-window", 5),
    ]:
        p.add_argument("--" + name, type=type(default), default=default)
    p.add_argument("--calibration", type=Path)
    p.add_argument("--grass-filter", action="store_true", help="Retain footpoints on the estimated grass surface")
    p.add_argument("--roi", type=json.loads)
    p.add_argument("--jerseys", nargs=2)
    p.add_argument("--tiled", action="store_true")
    p.add_argument("--activity-limits", nargs=4, type=float, default=[0.5, 2, 4, 6])
    p.add_argument("--reverse-attack", action="store_true")
    p.add_argument(
        "--overlays",
        nargs="*",
        choices=["boxes", "ids", "clock", "trails", "confidence"],
        default=["boxes", "ids", "clock", "trails"],
    )
    s = sub.add_parser("synthetic")
    s.add_argument("--output", type=Path, required=True)
    a = vars(parser.parse_args())
    command = a.pop("command")
    if command == "synthetic":
        from .synthetic import generate

        return generate(a["output"])
    if a["calibration"]:
        a["calibration"] = json.loads(a["calibration"].read_text())
    print(analyze(a.pop("input"), **a))


if __name__ == "__main__":
    main()
