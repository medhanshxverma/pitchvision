"""Paired 5-second detector/tracker timing. Run both orders on independent windows."""

import json
from pathlib import Path
from pitchvision.pipeline import analyze


def main():
    rows = []
    for sequence, order in [("teamside", [False, True]), ("teamlate", [True, False])]:
        for tiled in order:
            name = "tiles" if tiled else "full"
            dest = Path("evidence/timing") / (sequence + "-" + name)
            if not (dest / "metadata.json").exists():
                analyze(
                    Path("data/teamtrack") / (sequence + ".mp4"),
                    dest,
                    width=3900,
                    model="models/yolov8s.pt",
                    duration=5,
                    fps=25,
                    stride=5,
                    imgsz=960,
                    conf=0.12,
                    tracker="bytetrack.yaml",
                    tiled=tiled,
                    title=sequence + " / " + name + " / paired timing",
                    credit="TeamTrack (Scott et al.), MIT; https://www.kaggle.com/datasets/atomscott/teamtrack/versions/6",
                )
            m = json.loads((dest / "metadata.json").read_text())
            rows.append(
                dict(
                    window=sequence,
                    method=name,
                    frames=m["frames_analyzed"],
                    threads=m["host"]["cpu_threads"],
                    inference_seconds=m["inference_seconds"],
                    processing_seconds=m["processing_seconds"],
                )
            )
    Path("web/data/field-timing.js").write_text(
        "window.PV_TIMING=" + json.dumps(rows) + ";"
    )
    Path("evidence/timing.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
