"""Render the silent 75-second recruiter walkthrough from actual outputs and UI captures."""

import json
import tempfile
import textwrap
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

from pitchvision.media import ffmpeg, verify

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "outputs/demo_tracking"
SHOTS = ROOT / "assets/screenshots"
FONTS = [
    Path("/usr/share/fonts/truetype/dejavu"),
    Path("/System/Library/Fonts/Supplemental"),
]


def font(size, bold=False):
    names = (
        ["DejaVuSans-Bold.ttf", "Arial Bold.ttf"]
        if bold
        else ["DejaVuSans.ttf", "Arial.ttf"]
    )
    for folder in FONTS:
        for name in names:
            if (folder / name).exists():
                return ImageFont.truetype(str(folder / name), size)
    return ImageFont.load_default(size=size)


def lines(draw, at, txt, limit, size, color):
    x, y = at
    f = font(size)
    for line in textwrap.wrap(txt, width=limit):
        draw.text((x, y), line, font=f, fill=color)
        y += size + 10
    return y


def card(title, subtitle):
    canvas = Image.new("RGB", (1280, 720), "#0d1a17")
    d = ImageDraw.Draw(canvas)
    d.text((52, 28), "PitchVision", font=font(26, True), fill="#7ee6ac")
    d.text((52, 73), title, font=font(42, True), fill="#eaf2ed")
    d.text((54, 137), subtitle, font=font(20), fill="#b2c9bc")
    return canvas, d


def shot(canvas, file):
    im = Image.open(file).convert("RGB")
    im.thumbnail((1170, 488))
    canvas.paste(im, ((1280 - im.width) // 2, 179 + (488 - im.height) // 2))


def make():
    meta = json.loads((WORK / "metadata.json").read_text())
    rows = pd.read_csv(WORK / "tracks.csv")
    dest = ROOT / "assets/demo/PitchVision-showcase.mp4"
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        parts = []

        def segment(duration, canvas, video=None):
            n = len(parts)
            png = base / f"{n}.png"
            canvas.save(png)
            p = base / f"{n}.mp4"
            args = ["-loop", "1", "-framerate", "24", "-i", png]
            if video:
                args += [
                    "-i",
                    video,
                    "-filter_complex",
                    "[1:v]scale=862:484[v];[0:v][v]overlay=50:182:shortest=0[out]",
                    "-map",
                    "[out]",
                ]
            args += [
                "-t",
                duration,
                "-an",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-preset",
                "veryfast",
                "-crf",
                "22",
                "-pix_fmt",
                "yuv420p",
                p,
            ]
            ffmpeg(args)
            parts.append(p)

        canvas, d = card(
            "Reading a training session", "Original footage  /  Footballers by Evworo"
        )
        lines(
            d,
            (945, 202),
            "A ground-level camera follows a training session. The source is a twelve-second excerpt.",
            23,
            22,
            "#d5e4dc",
        )
        segment(9, canvas, WORK / "original.mp4")
        canvas, d = card(
            "Detecting and tracking people",
            "YOLOv8s  /  ByteTrack  /  12 analyzed frames per second",
        )
        lines(
            d,
            (945, 202),
            "Boxes show current observations. Each number follows one track segment while the tracker can maintain the association.",
            23,
            22,
            "#d5e4dc",
        )
        segment(12, canvas, WORK / "annotated.mp4")
        canvas, d = card(
            "Where the tracks moved",
            "Image coordinates in pixels. Gaps break the path.",
        )
        shot(canvas, WORK / "trajectories_px.png")
        segment(12, canvas)
        canvas, d = card(
            "Where observations accumulated",
            "A brighter cell contains a larger share of the visible positions.",
        )
        shot(canvas, WORK / "heatmap_px.png")
        segment(6, canvas)
        canvas, d = card(
            "Spacing in an overhead view",
            "Normalized midfield window  /  Each dotted edge connects nearest visible tracks.",
        )
        shot(canvas, ROOT / "outputs/demo_tactical/spacing_normalized.png")
        d.text(
            (55, 675),
            "Position data from Marc Espejo's Pexels footage (33996111). Field dimensions unverified.",
            font=font(17),
            fill="#b2c9bc",
        )
        segment(6, canvas)
        canvas, d = card(
            "Reviewing an analysis",
            "The local dashboard reads the same saved observations as the exports.",
        )
        shot(canvas, SHOTS / "dashboard.png")
        segment(6, canvas)
        canvas, d = card(
            "Inspecting a track",
            "The player view lets an analyst filter track segments and time.",
        )
        shot(canvas, SHOTS / "players.png")
        segment(7, canvas)
        canvas, d = card(
            "Tracing a number back to the frame",
            "Frame → YOLOv8 box → track ID → position → movement report",
        )
        d.text(
            (56, 206),
            f"{len(rows):,} recorded positions across {meta['frames_analyzed']} analyzed frames",
            font=font(31, True),
            fill="#7ee6ac",
        )
        d.text((56, 284), "First recorded positions", font=font(25), fill="#ceddd4")
        tab = rows.head(5)[
            ["frame_id", "track_id", "confidence", "image_x", "image_y"]
        ].round(2)
        for j, (col, values) in enumerate(tab.items()):
            x = 60 + j * 225
            d.text((x, 351), col, font=font(20, True), fill="#acc1b4")
            for k, v in enumerate(values):
                d.text((x, 402 + k * 43), str(v), font=font(21), fill="white")
        segment(10, canvas)
        canvas, d = card(
            "Footage and source", "PitchVision  /  reconstructed December 2026"
        )
        lines(
            d,
            (55, 220),
            "Footballers by Evworo, via Wikimedia Commons. The excerpt was trimmed, resized, muted and annotated. This video adaptation is licensed CC BY-SA 3.0.",
            78,
            24,
            "#d5e4dc",
        )
        d.text(
            (55, 390),
            "commons.wikimedia.org/wiki/File:Footballers.webm",
            font=font(23),
            fill="#7ee6ac",
        )
        d.text(
            (55, 437),
            "creativecommons.org/licenses/by-sa/3.0/",
            font=font(23),
            fill="#7ee6ac",
        )
        lines(
            d,
            (55, 520),
            "Original project by Medhansh Verma. Codex assisted with the reconstruction, implementation, testing and documentation.",
            80,
            21,
            "#b4c8bd",
        )
        segment(7, canvas)
        manifest = base / "concat.txt"
        manifest.write_text("".join(f"file '{p.name}'\n" for p in parts))
        ffmpeg(
            [
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                manifest,
                "-c",
                "copy",
                "-metadata",
                "title=PitchVision | Soccer analysis",
                "-metadata",
                "comment=Footballers by Evworo, CC BY-SA 3.0 https://creativecommons.org/licenses/by-sa/3.0/ | Trimmed, annotated and composed.",
                "-movflags",
                "+faststart",
                dest,
            ]
        )
    print(verify(dest))


if __name__ == "__main__":
    make()
