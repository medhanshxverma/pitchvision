"""Summarize recorded pipeline timings for complete real runs."""

import json
from pathlib import Path

import pandas as pd

if __name__ == "__main__":
    records = []
    for p in sorted(Path("outputs").glob("*/metadata.json")):
        m = json.loads(p.read_text())
        if m["kind"] != "real":
            continue
        records.append(
            dict(
                run=p.parent.name,
                model=m["model"],
                imgsz=m["imgsz"],
                tiled=m["tiled"],
                width=m["prepared"]["width"],
                height=m["prepared"]["height"],
                clip_seconds=m["prepared"]["duration"],
                frames=m["frames_analyzed"],
                observations=m["observations"],
                track_segments=m["track_segments"],
                device=m["device"],
                processing_seconds=m["processing_seconds"],
                effective_fps=m["effective_fps"],
                inference_seconds=m["inference_seconds"],
                platform=m["host"]["platform"],
                python=m["host"]["python"],
            )
        )
    df = pd.DataFrame(records)
    df.to_csv("docs/benchmark.csv", index=False)
    print(df.to_string(index=False))
