"""Optional one-page printable summaries of completed analyses (reportlab required)."""

import argparse
import json
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit, ImageReader
from reportlab.pdfgen.canvas import Canvas


def render(path):
    m = json.loads((path / "metadata.json").read_text())
    pdf = Canvas(str(path / "summary.pdf"), pagesize=A4)
    w, h = A4
    pdf.setTitle("PitchVision | " + m["title"])
    pdf.setFillColor(HexColor("#14202b"))
    pdf.rect(0, h - 112, w, 112, fill=1, stroke=0)
    pdf.setFillColor(HexColor("#b3f36a"))
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(34, h - 32, "PITCHVISION  /  ANALYSIS REPORT")
    pdf.setFillColorRGB(1, 1, 1)
    pdf.setFont("Helvetica-Bold", 24)
    pdf.drawString(34, h - 70, m["title"])
    pdf.setFont("Helvetica", 10)
    pdf.drawString(
        34,
        h - 92,
        f"{m['prepared']['duration']:g} s  /  {m['prepared']['width']} x {m['prepared']['height']}  /  {m['prepared']['fps']:g} fps",
    )

    def image(file, x, y, w, h):
        im = ImageReader(str(path / file))
        a, b = im.getSize()
        scale = min(w / a, h / b)
        pdf.drawImage(
            im,
            x + (w - a * scale) / 2,
            y + (h - b * scale) / 2,
            width=a * scale,
            height=b * scale,
        )

    image("preview.jpg", 34, 485, w - 68, 231)
    pdf.setFillColor(HexColor("#172b36"))
    for i, (name, value) in enumerate(
        [
            ("Frames", m["frames_analyzed"]),
            ("Observations", m["observations"]),
            ("Segments", m["track_segments"]),
            (
                "Frames with tracks",
                f"{sum(v > 0 for v in m['counts'])}/{len(m['counts'])}",
            ),
        ]
    ):
        x = 35 + i * 134
        pdf.setFont("Helvetica", 9)
        pdf.drawString(x, 463, name)
        pdf.setFont("Helvetica-Bold", 20)
        pdf.drawString(x, 438, str(value))

    def paragraph(txt, y, size=10):
        pdf.setFont("Helvetica", size)
        for line in simpleSplit(txt, "Helvetica", size, w - 72):
            pdf.drawString(35, y, line)
            y -= size + 4
        return y

    unit = m.get("calibration", {})
    unit = (unit or {}).get("unit", "px")
    y = paragraph(
        f"{m['model']}  /  {m['tracker']}  /  inference size {m['imgsz']}  /  confidence {m['confidence']}  /  stride {m['stride']}",
        411,
    )
    y = paragraph(
        f"Measured throughput {m['effective_fps']:.2f} frames/s. Coordinate system: {unit}.",
        y,
    )
    image("heatmap_" + unit + ".png", 30, 215, 260, 150)
    image("trajectories_" + unit + ".png", 300, 215, 260, 150)
    y = paragraph(
        (m.get("calibration") or {}).get(
            "dimension_source",
            "Image position and displacement include camera movement. This clip has no physical scale.",
        ),
        193,
    )
    y = paragraph(
        "IDs identify observed segments. The same person can receive several IDs. Spectators and sideline staff may appear. The detailed HTML report and CSVs contain the evidence for this summary.",
        y - 8,
    )
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(35, y - 10, "Footage and modifications")
    # Keep licensing URLs available as live PDF links without overflowing their text area.
    credit = m.get("credit", "")
    parts = credit.split(" | ")
    lines = paragraph(parts[0].split(" https:")[0].split(" http:")[0], y - 28, 9)
    if len(parts) > 1:
        pdf.setFillColor(HexColor("#225864"))
        pdf.setFont("Helvetica", 9)
        pdf.drawString(35, lines, "Original file and source license")
        pdf.linkURL(parts[1], (34, lines - 2, 195, lines + 10), relative=0)
        paragraph(
            "Excerpt, muted, frame-rate normalized, resized and annotated.",
            lines - 16,
            9,
        )
    pdf.showPage()
    pdf.save()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folders", nargs="+", type=Path)
    for f in p.parse_args().folders:
        render(f)
