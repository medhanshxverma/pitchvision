"""Paired player-only MOT evaluation on the public, author-designated test split."""

import configparser
import json
from pathlib import Path
import numpy as np
import pandas as pd
from pitchvision.pipeline import analyze


def metrics(base, meta_path, media, gt, info):
    import motmetrics as mm

    acc = mm.MOTAccumulator(auto_id=True)
    m = json.loads(meta_path.read_text())
    cfg = configparser.ConfigParser()
    cfg.read(info)
    src = cfg["Sequence"]
    width, height = m["prepared"]["width"], m["prepared"]["height"]
    assert m["prepared"]["fps"] == float(src["framerate"])
    gt = pd.read_csv(
        gt,
        header=None,
        names=[
            "frame",
            "person",
            "x",
            "y",
            "w",
            "h",
            "use",
            "class",
            "visibility",
            "unused",
        ],
    )
    # The soccer conversion puts the ball after the two 11-player squads. Check
    # the exact object profiles before admitting a new release to this evaluator.
    assert set(gt.person.unique()) == set(range(23))
    assert (
        gt[gt.person == 22].h.median() < 12
        and gt[gt.person != 22].groupby("person").h.median().min() > 15
    )
    gt = gt[(gt.person < 22) & (gt.use == 1)]
    predictions = pd.read_csv(base / "tracks.csv")
    pred_sizes = predictions.groupby("frame_id").size()
    for frame in range(0, m["frames_analyzed"] * m["stride"], m["stride"]):
        ref = gt[gt.frame == frame + 1]
        hyp = predictions[predictions.frame_id == frame]
        xywh = ref[["x", "y", "w", "h"]].to_numpy(dtype=float) * [
            width / int(src["imwidth"]),
            height / int(src["imheight"]),
            width / int(src["imwidth"]),
            height / int(src["imheight"]),
        ]
        boxes = hyp[["bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2"]].to_numpy()
        xyxy = xywh.copy()
        xyxy[:, 2:] += xywh[:, :2]
        inter = np.maximum(
            0,
            np.minimum(xyxy[:, None, 2:], boxes[None, :, 2:])
            - np.maximum(xyxy[:, None, :2], boxes[None, :, :2]),
        ).prod(axis=2)
        union = (
            xywh[:, 2:].prod(axis=1)[:, None]
            + (boxes[:, 2:] - boxes[:, :2]).prod(axis=1)[None, :]
            - inter
        )
        iou = np.divide(inter, union, out=np.zeros_like(inter), where=union > 0)
        distances = np.where(iou >= 0.5, 1 - iou, np.nan)
        ids = hyp.segment_id.to_numpy(dtype=int) * 1000000 + hyp.track_id.to_numpy(
            dtype=int
        )
        acc.update(ref.person.tolist(), ids.tolist(), distances)
    mh = mm.metrics.create()
    names = [
        "num_frames",
        "num_objects",
        "num_predictions",
        "num_misses",
        "num_false_positives",
        "num_switches",
        "num_fragmentations",
        "precision",
        "recall",
        "idf1",
        "mota",
    ]
    result = mh.compute(acc, metrics=names, name="run").iloc[0]
    return {
        k: int(result[k]) if k.startswith("num_") else round(float(result[k]), 5)
        for k in names
    } | {"inference_seconds": round(m["inference_seconds"], 3)}


def main():
    rows = []
    table = []
    for s in json.loads(Path("data/field_manifest.json").read_text()):
        if not s.get("dataset"):
            continue
        key = s["key"]
        source = Path("data/teamtrack") / s["raw_filename"]
        for tiled in [False, True]:
            folder = Path("outputs" if tiled else "evidence/baselines") / (
                ("field_" if tiled else "") + key
            )
            if not tiled and not (folder / "metadata.json").exists():
                opts = s["options"] | dict(
                    tiled=False, model="models/yolov8s.pt", conf=0.12
                )
                analyze(
                    source,
                    folder,
                    title=s["title"] + " / full frame",
                    duration=30,
                    credit="TeamTrack, Scott et al. MIT. https://www.kaggle.com/datasets/atomscott/teamtrack",
                    **opts,
                )
            if not (folder / "metadata.json").exists():
                continue
            score = metrics(
                folder,
                folder / "metadata.json",
                source,
                source.with_suffix(".gt.txt"),
                source.with_suffix(".ini"),
            )
            rows.append(
                dict(
                    sequence=s["source_title"],
                    method="Tiled" if tiled else "Full frame",
                    **score,
                )
            )
            table.append(
                {
                    "Window": s["source_title"].split("_")[-2],
                    "Method": rows[-1]["method"],
                    "Frames": score["num_frames"],
                    "Precision": f"{score['precision']:.1%}",
                    "Recall": f"{score['recall']:.1%}",
                    "IDF1": f"{score['idf1']:.1%}",
                    "ID switches": score["num_switches"],
                }
            )
    Path("evidence/field_benchmark.json").write_text(json.dumps(rows, indent=2) + "\n")
    Path("web/data/field-eval.js").write_text(
        "window.PV_EVAL=" + json.dumps(table) + ";"
    )


if __name__ == "__main__":
    main()
