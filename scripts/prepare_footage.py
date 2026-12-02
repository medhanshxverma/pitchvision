"""Prepare a source excerpt. Field recipe start, duration, width and FPS are in data/field_manifest.json."""
import argparse

from pitchvision.media import ffmpeg, prepare

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--duration", type=float, default=12)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--fps", type=float, default=12)
    p.add_argument("--sample", help="Extract first prepared frame as a JPEG")
    a = p.parse_args()
    print(prepare(a.input, a.output, a.start, a.duration, a.width, a.fps))
    if a.sample:
        ffmpeg(["-i", a.output, "-frames:v", "1", a.sample])
