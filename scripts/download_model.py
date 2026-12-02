"""Fetch the exact upstream weights used for this reconstruction."""

import argparse
import json
from pathlib import Path
from shutil import copyfileobj
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

from pitchvision.media import sha256

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("name", choices=["yolov8n", "yolov8s"], nargs="?", default="yolov8n")
    a = p.parse_args()
    entry = json.loads(Path("configs/models.json").read_text())[a.name]
    target = Path("models") / (a.name + ".pt")
    target.parent.mkdir(exist_ok=True)
    if not target.exists() or sha256(target) != entry["sha256"]:
        with NamedTemporaryFile(dir=target.parent, delete=False) as f:
            tmp = Path(f.name)
        try:
            with (
                urlopen(entry["url"], timeout=90) as response,
                tmp.open("wb") as handle,
            ):
                copyfileobj(response, handle)
            if sha256(tmp) != entry["sha256"]:
                raise SystemExit("Unexpected model hash")
            tmp.replace(target)
        finally:
            tmp.unlink(missing_ok=True)
    print(target, entry["sha256"])
