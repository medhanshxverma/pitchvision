"""Re-render the exported video from the original frames and immutable tracking CSV."""

import argparse
import json
import subprocess
import tempfile
from collections import defaultdict, deque
from pathlib import Path

import cv2
import pandas as pd

from pitchvision.media import credit_video, verify
from pitchvision.tracking import draw


def render(folder):
    meta = json.loads((folder / "metadata.json").read_text())
    raw = pd.read_csv(folder / "tracks.csv")
    groups = dict(tuple(raw.groupby("frame_id")))
    cap = cv2.VideoCapture(str(folder / "original.mp4"))
    w, h = (meta["prepared"][k] for k in ("width", "height"))
    rate = meta["prepared"]["fps"] / meta["stride"]
    trails = defaultdict(lambda: deque(maxlen=18))
    last = {}
    peak = -1
    with tempfile.TemporaryDirectory(dir=folder) as work:
        dest = Path(work) / "annotated.mp4"
        proc = subprocess.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "bgr24",
                "-s",
                f"{w}x{h}",
                "-r",
                str(rate),
                "-i",
                "-",
                "-an",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(dest),
            ],
            stdin=subprocess.PIPE,
        )
        try:
            for frame in range(int(cap.get(cv2.CAP_PROP_FRAME_COUNT))):
                ok, image = cap.read()
                if not ok:
                    raise OSError("Read failed")
                if frame % meta["stride"]:
                    continue
                rows = groups.get(frame)
                n = 0 if rows is None else len(rows)
                for r in [] if rows is None else rows.itertuples():
                    key = (r.segment_id, r.track_id)
                    if last.get(key) != frame - meta["stride"]:
                        trails[key].clear()
                    last[key] = frame
                    trails[key].append((int(r.image_x), int(r.image_y)))
                    draw(
                        image,
                        (r.bbox_x1, r.bbox_y1, r.bbox_x2, r.bbox_y2),
                        r.track_id,
                        r.team_id,
                        list(trails[key]),
                        r.confidence,
                        meta["overlays"],
                    )
                if "clock" in meta["overlays"]:
                    cv2.rectangle(image, (6, 7), (214, 35), (20, 35, 29), -1)
                    cv2.putText(
                        image,
                        f"{frame / meta['prepared']['fps']:05.2f}s   {n} tracks",
                        (14, 27),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.56,
                        (222, 244, 230),
                        1,
                        cv2.LINE_AA,
                    )
                if n > peak:
                    cv2.imwrite(str(Path(work) / "preview.jpg"), image)
                    peak = n
                proc.stdin.write(image.tobytes())
        finally:
            cap.release()
            proc.stdin.close()
            status = proc.wait()
        if status:
            raise OSError("Encoder failed")
        credit_video(dest, meta["credit"])
        assert abs(verify(dest)["duration"] - meta["frames_analyzed"] / rate) < 0.11
        dest.replace(folder / "annotated.mp4")
        (Path(work) / "preview.jpg").replace(folder / "preview.jpg")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", nargs="+", type=Path)
    for folder in parser.parse_args().folders:
        render(folder)
