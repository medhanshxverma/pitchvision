"""Use the first video stream. Normalize upload timing before inference."""

import hashlib
import json
import statistics
import subprocess
from fractions import Fraction
from pathlib import Path


def sha256(path):
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def probe(path):
    raw = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(path),
        ]
    )
    info = json.loads(raw)
    if not info["streams"]:
        raise ValueError("File has no video stream")
    s = info["streams"][0]
    rate = s.get("avg_frame_rate", "0/0")
    reported = float(Fraction(rate)) if rate != "0/0" else None
    effective = reported
    timing_basis = "container average"
    if reported is None or reported > 300 or reported <= 0:
        raw_times = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-read_intervals",
                "%+2",
                "-show_entries",
                "frame=best_effort_timestamp_time",
                "-of",
                "json",
                str(path),
            ]
        )
        pts = [
            float(f["best_effort_timestamp_time"])
            for f in json.loads(raw_times)["frames"]
            if "best_effort_timestamp_time" in f
        ]
        deltas = [b - a for a, b in zip(pts, pts[1:]) if b > a]
        effective = round(1 / statistics.median(deltas), 5) if deltas else None
        timing_basis = "inverse median presentation interval in first two seconds"
    return dict(
        reported_fps=reported,
        fps_basis=timing_basis,
        width=s["width"],
        height=s["height"],
        codec=s["codec_name"],
        fps=effective,
        duration=float(info["format"]["duration"]),
        bytes=Path(path).stat().st_size,
    )


def ffmpeg(args):
    subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-y", *map(str, args)],
        check=True,
    )


def verify(path):
    info = probe(path)
    if info["duration"] <= 0:
        raise ValueError("Video is empty")
    ffmpeg(["-i", path, "-map", "0:v:0", "-f", "null", "-"])
    return info


def prepare(source, target, start=0, duration=12, width=1280, fps=12):
    if min(duration, width, fps) <= 0 or start < 0 or width % 2:
        raise ValueError("Invalid segment, frame rate or width (must be even)")
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".partial.mp4")
    try:
        ffmpeg(
            [
                "-ss",
                start,
                "-i",
                source,
                "-map",
                "0:v:0",
                "-t",
                duration,
                "-map_metadata",
                "0",
                "-an",
                "-vf",
                f"fps={fps},scale='min({width},iw)':-2",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-preset",
                "veryfast",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                tmp,
            ]
        )
        info = verify(tmp)
        tmp.replace(target)
        return info
    finally:
        tmp.unlink(missing_ok=True)


def credit_video(path, credit):
    """Copy the encoded streams and attach portable attribution to the container."""
    if not credit:
        return
    path = Path(path)
    temp = path.with_suffix(".credit.mp4")
    try:
        ffmpeg(
            [
                "-i",
                path,
                "-map",
                "0",
                "-c",
                "copy",
                "-metadata",
                f"comment={credit}",
                "-movflags",
                "+faststart",
                temp,
            ]
        )
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
