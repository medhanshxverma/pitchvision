"""Build local, lazy-loadable browser payloads from measured run outputs."""

import base64
import gzip
import json
from pathlib import Path

import pandas as pd

from .media import ffmpeg


def clean(value):
    return json.loads(
        pd.Series([value], dtype=object).to_json(orient="values", double_precision=8)
    )[0]


def build_run(folder, category, source, output, key=None):
    m = json.loads((folder / "metadata.json").read_text())
    key = key or folder.name
    rows = pd.read_csv(folder / "observations.csv")
    image = rows[rows.unit == "px"].copy()
    coords = rows[rows.unit != "px"].set_index(["frame_id", "segment_id", "track_id"])
    records = []
    for r in image.itertuples():
        ix = (r.frame_id, r.segment_id, r.track_id)
        p = coords.loc[ix] if ix in coords.index else None
        records.append(
            [
                r.frame_id,
                f"{r.segment_id}:{r.track_id}",
                r.bbox_x1,
                r.bbox_y1,
                r.bbox_x2,
                r.bbox_y2,
                r.confidence,
                r.team_id,
                r.pitch_x,
                r.pitch_y,
                r.run,
                r.step_distance,
                r.dt,
                r.smooth_speed,
                *(
                    [
                        p["run"],
                        p["step_distance"],
                        p["dt"],
                        p["smooth_speed"],
                        p["activity"],
                    ]
                    if p is not None
                    else [None] * 5
                ),
            ]
        )
    size = image.groupby(["segment_id", "track_id"]).size()
    meta = dict(
        key=key,
        analyzedAt=int((folder / "metadata.json").stat().st_mtime),
        title=m["title"],
        category=category,
        path=folder.as_posix(),
        duration=m["prepared"]["duration"],
        width=m["prepared"]["width"],
        height=m["prepared"]["height"],
        fps=m["prepared"]["fps"],
        stride=m["stride"],
        frames=m["frames_analyzed"],
        segments=len(size),
        observations=len(image),
        model=m["model"],
        tracker=m["tracker"],
        kind=m["kind"],
        source=source,
        cal=m.get("calibration"),
        expiry=m.get("calibration_invalid_from"),
        speed=m["effective_fps"],
        conf=m.get("confidence"),
        imgsz=m.get("imgsz"),
        tiled=m.get("tiled", False),
        frameCoverage=sum(n > 0 for n in m["counts"]) / max(1, len(m["counts"])),
        median=float(size.median()) if len(size) else 0,
        files=sorted(
            p.name
            for p in folder.iterdir()
            if p.is_file()
            and p.suffix in [".mp4", ".csv", ".json", ".png", ".html", ".pdf", ".log"]
        ),
    )
    output.mkdir(exist_ok=True, parents=True)
    dest = output / (key + ".js")
    dest.write_text(
        "window.PV_DATA["
        + json.dumps(key)
        + "]="
        + json.dumps(clean(records), separators=(",", ":"))
        + ";"
    )
    if (folder / "original.mp4").exists():
        ffmpeg(
            [
                "-ss",
                min(0.75, m["prepared"]["duration"] / 3),
                "-i",
                folder / "original.mp4",
                "-frames:v",
                "1",
                "-vf",
                "scale=640:-2",
                output / (key + ".jpg"),
            ]
        )
    files = {
        name: base64.b64encode(
            gzip.compress((folder / name).read_bytes(), mtime=0)
        ).decode()
        for name in meta["files"]
        if not name.endswith(".mp4")
    }
    (output / (key + ".exports.js")).write_text(
        "window.PV_EXPORTS["
        + json.dumps(key)
        + "]="
        + json.dumps(files, separators=(",", ":"))
        + ";"
    )
    return clean(meta)


def build():
    from scripts.process_v2 import RECIPES

    folder = Path("web/data")
    items = json.loads(Path("data/commons_manifest.json").read_text())
    runs = []
    for key, source, _, category, _ in RECIPES:
        root = Path("outputs") / ("v2_" + key)
        if not (root / "metadata.json").exists():
            continue
        m = next(v for v in items if v["id"] == source)
        runs.append(
            build_run(
                root,
                category,
                {
                    k: m[k]
                    for k in (
                        "creator",
                        "license",
                        "license_url",
                        "source_url",
                        "title",
                    )
                },
                folder,
                key,
            )
        )
    field_manifest = Path("data/field_manifest.json")
    for record in json.loads(field_manifest.read_text()) if field_manifest.exists() else []:
        root = Path("outputs") / ("field_" + record["key"])
        if (root / "metadata.json").is_file():
            source = {k: record[k] for k in ["creator", "license", "license_url", "source_url"]}
            source["title"] = record["source_title"]
            runs.append(build_run(root, record["category"], source, folder, record["key"]))
    fixture = build_run(
        Path("outputs/synthetic_fixture"),
        "Synthetic validation",
        dict(
            creator="PitchVision",
            license="Project fixture",
            source_url="",
            title="Known positions",
        ),
        folder,
        "fixture",
    )
    evidence = {
        p.name: base64.b64encode(gzip.compress(p.read_bytes(), mtime=0)).decode()
        for p in Path("evidence").iterdir()
        if p.name
        in (
            "experiments.json",
            "wide_angle.json",
            "ball.json",
            "trial_yolov8s_1280_default.csv",
            "trial_yolov8s_1280_motion_loose.csv",
        )
    }
    (folder / "experiments.exports.js").write_text(
        "window.PV_EXPORTS.experiments="
        + json.dumps(evidence, separators=(",", ":"))
        + ";"
    )
    trials = json.loads(Path("evidence/experiments.json").read_text())
    (folder / "index.js").write_text(
        "window.PV_DATA={};window.PV_INDEX="
        + json.dumps(
            dict(runs=runs, fixture=fixture, trials=trials), separators=(",", ":")
        )
        + ";"
    )


if __name__ == "__main__":
    build()
