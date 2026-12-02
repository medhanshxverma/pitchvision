"""Record the real offline viewer and assemble a 69-second silent, captioned demo."""

import argparse, json, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright


def main(browser, out):
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        shots = Path("assets/screenshots/field")
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=browser, args=["--no-sandbox"])
            p = b.new_page(
                viewport={"width": 1280, "height": 760},
                device_scale_factor=1,
                offline=True,
            )
            p.goto(Path("PitchVision.html").resolve().as_uri())
            p.wait_for_selector("#heroFilm")
            p.locator("#heroFilm").click()
            p.wait_for_function("$('film')?.readyState>=2")
            p.locator("#visualPreset").select_option("Broadcast")
            # Match timestamps are advanced at authored intervals and each frame
            # is captured after the video seek has settled with its matching lens.
            for i in range(60):
                stamp = 10 + i / 6
                p.evaluate("t=>seek(t)", stamp)
                p.wait_for_function(
                    "v=>Math.abs($('film').currentTime-v)<.03&&!$('film').seeking",
                    arg=stamp,
                )
                p.screenshot(path=temp / f"film{i:03d}.jpg", type="jpeg", quality=80)
            b.close()
        font = lambda n: ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", n
        )
        bold = lambda n: ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", n
        )
        score = json.loads(Path("evidence/field_benchmark.json").read_text())
        row = next(r for r in score if r["method"] == "Tiled")
        segments = [
            (
                "01 / EXPLORE",
                "A match starts with a question.",
                "The opening pitch uses Metrica Sports positions from Sample Game 1.",
                shots / "explore.png",
                7,
            ),
            (
                "02 / FILM ROOM",
                "Follow the same frame.",
                "Real Madrid, CC BY 3.0. The camera view and the Tactical Lens share one clock.",
                None,
                10,
            ),
            (
                "03 / PLAYER LAB",
                "What did one track actually cover?",
                "A track ends when the model loses the person. Its path counts observed intervals.",
                shots / "player-lab.png",
                7,
            ),
            (
                "04 / MATCH NOTEBOOK",
                "Save the sequence, then return to the frame.",
                "Bookmarks retain the clip, time, selected tracks, note and tactical snapshot.",
                shots / "notebook.png",
                7,
            ),
            (
                "05 / MODEL COMPARISON",
                "Watch the same twelve seconds twice.",
                "Ground-level training: default ByteTrack on the left, revised BoT-SORT on the right.",
                shots / "comparison.png",
                8,
            ),
            (
                "06 / RESEARCH LAB",
                "Count the missed players.",
                "TeamTrack first window: %.1f%% recall at IoU 0.5, %d ID switches."
                % (row["recall"] * 100, row["num_switches"]),
                Path("web/data/teamside-reference.jpg"),
                9,
            ),
            (
                "07 / DATA ROOM",
                "Read a pass on the provider clock.",
                "Metrica supplies synchronized events and positions. SkillCorner flags extrapolations.",
                shots / "data-room.png",
                8,
            ),
            (
                "08 / MATCH COLLECTION",
                "Take a sequence apart.",
                "Open PitchVision.html, choose a clip, then inspect or export its tracking observations.",
                shots / "collection.png",
                8,
            ),
            (
                "CREDITS",
                "PitchVision · Field edition",
                "AI-assisted reconstruction. Dataset and footage attributions travel with the project.",
                shots / "research.png",
                5,
            ),
        ]

        def compose(img, tag, heading, desc):
            canvas = Image.new("RGB", (1280, 800), "#f2f1e8")
            d = ImageDraw.Draw(canvas)
            d.rectangle([0, 0, 1280, 42], fill="#172b23")
            d.text((24, 7), "pitchvision.", font=bold(22), fill="#dbfc7b")
            d.text((1010, 12), tag, font=font(14), fill="white")
            img = img.convert("RGB")
            img.thumbnail((1218, 605))
            canvas.paste(img, ((1280 - img.width) // 2, 49 + (605 - img.height) // 2))
            d.line((30, 665, 1250, 665), fill="#9aa396", width=1)
            d.text((32, 678), heading, font=bold(30), fill="#183124")
            d.text((33, 730), desc, font=font(18), fill="#435546")
            return canvas

        credits = json.loads(
            Path("data/commons_manifest.json").read_text()
        ) + json.loads(Path("data/field_manifest.json").read_text())
        credit = (
            "PitchVision composite, CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/. Footage clipped, resized, muted and annotated. External map: Metrica Sports, https://github.com/metrica-sports/sample-data. SkillCorner, MIT, https://github.com/SkillCorner/opendata. "
            + " | ".join(
                dict.fromkeys(
                    " / ".join(
                        str(item.get(k, ""))
                        for k in ["creator", "source_url", "license", "license_url"]
                    )
                    for item in credits
                )
            )
        )
        cmd = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "image2pipe",
            "-vcodec",
            "mjpeg",
            "-r",
            "6",
            "-i",
            "-",
            "-an",
            "-vf",
            "fps=24",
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
            "-movflags",
            "+faststart",
            "-metadata",
            "comment=" + credit,
            str(out),
        ]
        import io

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for tag, heading, desc, file, seconds in segments:
            if file:
                buf = io.BytesIO()
                compose(Image.open(file), tag, heading, desc).save(
                    buf, format="JPEG", quality=88
                )
                for _ in range(seconds * 6):
                    proc.stdin.write(buf.getvalue())
            else:
                for i in range(seconds * 6):
                    compose(
                        Image.open(temp / f"film{i:03d}.jpg"), tag, heading, desc
                    ).save(proc.stdin, "JPEG", quality=86)
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("Showcase encoding failed")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--browser", required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    main(a.browser, a.output)
