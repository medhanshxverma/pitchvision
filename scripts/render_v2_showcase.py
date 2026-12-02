"""Build the recruiter walkthrough from real browser captures and original credits."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path.cwd()
SHOTS = ROOT / "assets/screenshots/v2"


def font(size, bold=False):
    return ImageFont.truetype("DejaVuSans" + ("-Bold" if bold else "") + ".ttf", size)


def board(title, lines):
    im = Image.new("RGB", (1440, 910), "#0d141d")
    d = ImageDraw.Draw(im)
    d.text(
        (84, 65),
        "PITCHVISION   /   FOOTBALL INTELLIGENCE",
        font=font(23, True),
        fill="#b3f36a",
    )
    d.text((80, 160), title, font=font(55, True), fill="#edf1f4")
    for i, (a, b) in enumerate(lines):
        y = 300 + i * 99
        d.line((84, y - 18, 1355, y - 18), fill="#34414d", width=2)
        d.text((84, y), a, font=font(26, True), fill="#b4e997")
        d.text((440, y), b, font=font(25), fill="#d1dce3")
    return im


def compose(im, title, sub):
    bg = Image.new("RGB", (1440, 1000), "#101923")
    bg.paste(im.resize((1440, 866)), (0, 0))
    d = ImageDraw.Draw(bg)
    d.rectangle((0, 866, 1440, 869), fill="#b3f36a")
    d.text((39, 886), title, font=font(33, True), fill="#f1f5f8")
    d.text((40, 942), sub, font=font(23), fill="#c3cfd8")
    return bg


def main(motion):
    destination = ROOT / "assets/demo/PitchVision-V2-showcase.mp4"
    destination.parent.mkdir(exist_ok=True, parents=True)
    sources = json.loads(Path("data/commons_manifest.json").read_text())
    architecture = board(
        "How the analysis runs",
        [
            ("Input", "FFmpeg normalizes a bounded video excerpt."),
            ("Detection", "YOLOv8 finds people on each sampled frame."),
            ("Association", "ByteTrack or BoT-SORT maintains track state."),
            ("Measurements", "Pandas measures adjacent observations in valid units."),
            ("Playback", "The browser joins video time to saved frame IDs."),
        ],
    )
    credits = board(
        "Footage and credits",
        [
            ("Goal-area practice", "Like tears in rain  ·  CC BY-SA 4.0"),
            ("Overhead game", "Maximilian Schönherr  ·  CC BY-SA 4.0"),
            ("Ground + courtyard", "Evworo  ·  CC BY-SA 3.0"),
            ("Sand training", "Anasskoko  ·  CC BY-SA 4.0"),
            ("View from the stands", "Niels Elgaard Larsen  ·  CC BY-SA 3.0"),
        ],
    )
    parts = [
        (
            "match-library",
            6,
            "Six clips. Six different camera problems.",
            "119 seconds of licensed soccer footage, processed on a Linux CPU.",
        ),
        (
            "motion",
            9.6,
            "Film Room  /  Follow one frame across both views",
            "Boxes and positions update from the same saved tracking observations.",
        ),
        (
            "spotlight",
            6,
            "Player spotlight  /  A single observed ID",
            "The selected segment stays bright. Its lane shows where the tracker lost sight of it.",
        ),
        (
            "player-lab",
            8,
            "Player Lab  /  Inspect the evidence behind a track",
            "Trajectory gaps and occupancy cells come from observed positions.",
        ),
        (
            "tactical-board",
            7,
            "Tactical Board  /  Freeze a moment",
            "Four goal-post landmarks define a local normalized window. Field dimensions are unknown.",
        ),
        (
            "tracking-quality",
            7,
            "Tracking Quality  /  Count the short segments",
            "Set a minimum track length and inspect exactly how many observations it removes.",
        ),
        (
            "comparison-lab",
            7,
            "Comparison Lab  /  Replay the same 144 frames",
            "Baseline: 131 segments. Revised: 66. Correct identity still needs independent labels.",
        ),
        (
            "reports",
            6,
            "Reports  /  Export the underlying measurements",
            "CSV, JSON, annotated replay, spatial plots and a standalone HTML report.",
        ),
        (
            architecture,
            7,
            "December 2026 reconstruction  /  Medhansh Verma project",
            "AI-assisted implementation and testing with Codex. Pretrained Ultralytics YOLOv8.",
        ),
        (
            credits,
            8,
            "Adapted footage from Wikimedia Commons  /  Showcase CC BY-SA 4.0",
            "Excerpts, resizing, overlays and UI capture. Source links and licenses are in the video metadata.",
        ),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        lst = []
        for i, (source, seconds, title, caption) in enumerate(parts):
            video = tmp / f"{i}.mp4"
            base = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
            if source == "motion":
                for j, p in enumerate(sorted(Path(motion).glob("*.jpg"))):
                    compose(Image.open(p), title, caption).save(
                        tmp / f"motion{j:03d}.jpg", quality=92
                    )
                inp = ["-framerate", "5", "-i", str(tmp / "motion%03d.jpg")]
            else:
                im = (
                    source
                    if isinstance(source, Image.Image)
                    else Image.open(SHOTS / (source + ".png"))
                )
                frame = tmp / f"{i}.jpg"
                compose(im, title, caption).save(frame, quality=94)
                inp = ["-loop", "1", "-framerate", "15", "-i", str(frame)]
            subprocess.run(
                base
                + inp
                + [
                    "-t",
                    str(seconds),
                    "-vf",
                    "fps=15,setsar=1",
                    "-an",
                    "-c:v",
                    "libx264",
                    "-threads",
                    "2",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "20",
                    "-pix_fmt",
                    "yuv420p",
                    str(video),
                ],
                check=True,
            )
            lst.append(f"file '{video}'")
        cat = tmp / "parts.txt"
        cat.write_text("\n".join(lst))
        credit = (
            "PitchVision V2. Adapted work CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/ . Changes: excerpts, frame-rate conversion, resizing, overlays and UI capture. "
            + " | ".join(
                f"{s['title']} — {s['creator']}, {s['license']}, {s['license_url']} {s['source_url']}"
                for s in sources
                if s["id"] != "stoppage"
            )
        )
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(cat),
                "-c",
                "copy",
                "-metadata",
                "comment=" + credit,
                "-movflags",
                "+faststart",
                str(destination),
            ],
            check=True,
        )
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-i",
                str(destination),
                "-f",
                "null",
                "-",
            ],
            check=True,
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("motion")
    main(p.parse_args().motion)
