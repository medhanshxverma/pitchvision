"""Check the complete archive's portable entry point and all catalog media paths."""

from pathlib import Path
import argparse
import hashlib
import json
import re
import zipfile


def verify(archive):
    with zipfile.ZipFile(archive) as z:
        bad = z.testzip()
        if bad:
            raise ValueError("Archive CRC failure: " + bad)
        names = set(z.namelist())
        base = "pitchvision-soccer-analytics/"

        def read(name):
            return z.read(base + name)

        index = json.loads(
            read("web/data/index.js").decode().split("window.PV_INDEX=", 1)[1][:-1]
        )
        checks = json.loads(read("docs/field/release-checks.json"))
        assert len(checks) == len(index["runs"])
        for ref in re.findall(
            r'(?:src|href)="([^"]+)"', read("PitchVision.html").decode()
        ):
            assert base + ref in names, ref
        for item in index["runs"]:
            key = item["key"]
            for suffix in [".jpg", ".js", ".exports.js"]:
                assert base + "web/data/" + key + suffix in names
            for name in item["files"]:
                assert base + item["path"] + "/" + name in names
            media = next(f["media"] for f in checks if f["key"] == key)
            for filename, data in media.items():
                with z.open(base + item["path"] + "/" + filename + ".mp4") as f:
                    assert (
                        hashlib.file_digest(f, "sha256").hexdigest() == data["sha256"]
                    )
        assert not any("/.pending-" in name or "/local_runs/" in name for name in names)
        print(
            len(names),
            "files,",
            len(checks),
            "real sequences, all catalog paths and media checksums verified",
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("zip", type=Path)
    verify(p.parse_args().zip)
