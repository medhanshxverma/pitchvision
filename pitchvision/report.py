import base64
import html
import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .metrics import movement, nearest_edges, occupancy


def figures(folder, rows, bounds, unit):
    for kind in ("trajectories", "heatmap", "spacing"):
        fig, ax = plt.subplots(figsize=(9, 5))
        fig.patch.set_facecolor("#101d1c")
        ax.set_facecolor("#152b27")
        if kind == "heatmap":
            grid = occupancy(rows, bounds)
            image = ax.imshow(
                grid,
                extent=(0, bounds[0], bounds[1], 0),
                aspect="auto",
                cmap="viridis",
                interpolation="nearest",
            )
            cb = fig.colorbar(image, ax=ax)
            cb.set_label("Share of observed positions", color="white")
            cb.ax.tick_params(colors="white")
        elif kind == "spacing":
            if len(rows):
                frame = rows.frame_id.value_counts().idxmax()
                visible = rows[rows.frame_id.eq(frame)]
                for a, b in nearest_edges(visible):
                    ax.plot([a[0], b[0]], [a[1], b[1]], ":", color="#92aa9f")
                for name, g in visible.groupby("team_id"):
                    ax.scatter(
                        g.x,
                        g.y,
                        label=name,
                        color={"A": "#55b9ff", "B": "#ffac73", "Unknown": "#c0cbd1"}[
                            name
                        ],
                    )
                    for r in g.itertuples():
                        ax.annotate(
                            str(r.track_id),
                            (r.x, r.y),
                            xytext=(4, 4),
                            textcoords="offset points",
                            color="white",
                        )
                ax.legend(title=f"Frame {frame}", loc="upper right")
        else:
            for _, part in rows.groupby(["segment_id", "track_id", "run"]):
                ax.plot(part.x, part.y, ".-", lw=1.3, ms=2)
        ax.set(
            xlim=(0, bounds[0]),
            ylim=(bounds[1], 0),
            xlabel=f"x ({unit})",
            ylabel=f"y ({unit})",
        )
        ax.tick_params(colors="white")
        ax.xaxis.label.set_color("white")
        ax.yaxis.label.set_color("white")
        ax.set_title(f"{kind.capitalize()}  |  {unit}", color="white", loc="left")
        fig.tight_layout()
        fig.savefig(folder / f"{kind}_{unit}.png", dpi=115)
        plt.close(fig)


def finish(folder, meta, started):
    tracks = pd.read_csv(folder / "tracks.csv")
    metrics = []
    groups = []
    steps = []
    for unit in ["px"] + (
        [meta["calibration"]["unit"]] if meta.get("calibration") else []
    ):
        pts, summary, teams = movement(tracks, meta, unit)
        bounds = (
            (meta["prepared"]["width"], meta["prepared"]["height"])
            if unit == "px"
            else meta["calibration"]["bounds"]
        )
        figures(folder, pts, bounds, unit)
        pts["unit"] = unit
        steps.append(pts)
        metrics.append(summary)
        groups.append(teams)
    pd.concat(steps).to_csv(folder / "observations.csv", index=False)
    summary = pd.concat(metrics)
    summary.to_csv(folder / "player_metrics.csv", index=False)
    pd.concat(groups).to_csv(folder / "team_metrics.csv", index=False)
    meta["track_segments"] = int(len(summary[summary.unit == "px"]))
    meta["processing_seconds"] = time.perf_counter() - started
    meta["effective_fps"] = meta["frames_analyzed"] / meta["processing_seconds"]
    (folder / "metadata.json").write_text(json.dumps(meta, indent=2, allow_nan=False))
    (folder / "processing.log").write_text(
        "\n".join(f"{i * meta['stride']}\t{n}" for i, n in enumerate(meta["counts"]))
        + "\n"
    )
    write_html(folder, meta, summary)


def write_html(folder, meta, summary):
    def img(path):
        kind = "jpeg" if path.suffix == ".jpg" else "png"
        enc = base64.b64encode(path.read_bytes()).decode()
        return (
            f'<img alt="{html.escape(path.stem)}" src="data:image/{kind};base64,{enc}">'
        )

    def facts(values):
        return (
            "<dl>"
            + "".join(
                "<div><dt>"
                + html.escape(str(k))
                + "</dt><dd>"
                + html.escape(str(v))
                + "</dd></div>"
                for k, v in values.items()
            )
            + "</dl>"
        )

    calibration = meta.get("calibration") or {}
    counts = meta["counts"]
    measured = summary[summary.unit == "px"]
    cfg = {
        k: meta[k]
        for k in (
            "model",
            "tracker",
            "confidence",
            "iou",
            "imgsz",
            "stride",
            "tiled",
            "grass_filter",
            "device",
            "smooth_window",
            "calibration",
            "source_sha256",
            "model_sha256",
        )
        if k in meta
    }
    cfg["prepared"] = meta["prepared"]
    cfg["source_start_seconds"] = meta.get("source_start_seconds", 0)
    (folder / "configuration.json").write_text(json.dumps(cfg, indent=2))
    tracks = pd.read_csv(folder / "tracks.csv")
    tracks.to_json(folder / "tracking.json", orient="records", double_precision=10)
    quality = {
        "frames": meta["frames_analyzed"],
        "observations": meta["observations"],
        "segments": len(measured),
        "frames_with_tracks": sum(bool(x) for x in counts),
        "elapsed_seconds": meta["processing_seconds"],
        "throughput_fps": meta["effective_fps"],
    }
    (folder / "quality.json").write_text(json.dumps(quality, indent=2))
    body = [
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PitchVision analysis report</title><style>*{box-sizing:border-box}body{background:#0d141d;color:#e3e9ec;font:16px/1.5 system-ui;margin:0 auto;padding:4vw;max-width:1150px}h1{font-size:clamp(28px,5vw,54px);line-height:1.1}small,dt{color:#a8bac5}dl,section.figures{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}dl div,figure{margin:0;border:1px solid #3a4858;padding:12px}dd{margin:0;overflow-wrap:anywhere}img{max-width:100%;display:block}td,th{text-align:left;padding:5px 10px;font-size:12px}article{overflow:auto}a{color:#b3f36a}@media print{body{background:white;color:black}dt,small{color:#333}article{overflow:visible}table{font-size:8px}button{display:none}}</style>',
        "<small>PitchVision / Analysis report</small><h1>"
        + html.escape(meta["title"])
        + "</h1>",
        "<p>"
        + html.escape(meta["kind"].capitalize())
        + " · "
        + str(meta["frames_analyzed"])
        + " analyzed frames · "
        + str(meta["observations"])
        + " observed positions · "
        + str(len(measured))
        + " track segments</p>",
    ]
    preview = folder / "preview.jpg"
    if preview.exists():
        body.append(img(preview))
    body += [
        "<h2>Processing and coverage</h2>",
        facts(
            {
                "Prepared video": f"{meta['prepared']['width']} × {meta['prepared']['height']} at {meta['prepared']['fps']} fps",
                "Duration": str(meta["prepared"]["duration"]) + " s",
                "Model": meta.get("model", "Fixture"),
                "Tracker": meta.get("tracker", "Fixture"),
                "Inference size": meta.get("imgsz", "—"),
                "Sampling stride": meta.get("stride", 1),
                "Frames with observations": f"{quality['frames_with_tracks']} / {len(counts)}",
                "Throughput": f"{meta['effective_fps']:.2f} analyzed frames/s",
            }
        ),
        "<h2>Interpretation</h2><p>"
        + html.escape(
            calibration.get(
                "dimension_source",
                "Image coordinates are measured in pixels. Camera motion contributes to displacement.",
            )
        )
        + "</p><p>Track IDs are segments. A person can receive more than one ID. Camera views can include spectators. Jersey estimates may remain unknown. A gap breaks the movement calculation.</p>",
        '<h2>Spatial measurements</h2><section class="figures">',
    ]
    for path in sorted(folder.glob("*.png")):
        body.append(
            "<figure>"
            + img(path)
            + "<figcaption>"
            + html.escape(path.stem.replace("_", " · "))
            + "</figcaption></figure>"
        )
    body += [
        "</section><h2>Track summaries</h2><article>",
        summary.round(3).to_html(index=False, na_rep="—"),
        "</article><h2>Footage credit</h2><p>"
        + html.escape(meta.get("credit") or "Local input or synthetic fixture")
        + "</p></html>",
    ]
    (folder / "report.html").write_text("\n".join(body))
