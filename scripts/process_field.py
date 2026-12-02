"""Acquire pinned files as needed, verify content, then process the selected sequences."""

import argparse
import hashlib
import json
from pathlib import Path
import requests
from pitchvision.pipeline import analyze


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=Path("data/field_raw"))
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--destination", type=Path, default=Path("outputs"))
    parser.add_argument("--acquire-only", action="store_true")
    args = parser.parse_args()
    args.raw.mkdir(parents=True, exist_ok=True)
    records = json.loads(Path("data/field_manifest.json").read_text())
    if args.only:
        unknown = set(args.only) - {r["key"] for r in records}
        if unknown:
            parser.error("Unknown sequence key: " + ", ".join(sorted(unknown)))
    for row in records:
        if args.only and row["key"] not in args.only:
            continue
        output = args.destination / ("field_" + row["key"])
        if (output / "metadata.json").exists() and not args.acquire_only:
            continue
        raw = args.raw / row["raw_filename"]
        if row.get("dataset"):
            raw = Path("data/teamtrack") / row["raw_filename"]
            if not raw.exists():
                import kagglehub

                raw = Path(
                    kagglehub.dataset_download(row["dataset"], path=row["member"])
                )
        if not raw.exists():
            tmp = raw.with_suffix(raw.suffix + ".part")
            with requests.get(
                row["download_url"], stream=True, timeout=120
            ) as response, tmp.open("wb") as out:
                response.raise_for_status()
                for chunk in response.iter_content(1024 * 1024):
                    out.write(chunk)
            with tmp.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != row["sha256"]:
                    tmp.unlink()
                    raise ValueError("Downloaded file checksum mismatch: " + str(raw))
            tmp.replace(raw)
        with raw.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != row["sha256"]:
                raise ValueError("Input checksum mismatch: " + str(raw))
        if args.acquire_only:
            print("Verified", raw, flush=True)
            continue
        credit = " | ".join(
            row[k]
            for k in [
                "source_title",
                "creator",
                "license",
                "license_url",
                "source_url",
                "changes",
            ]
        )
        opts = dict(
            model="models/yolov8s.pt", tracker="configs/botsort_motion.yaml", conf=0.12
        )
        opts.update(row["options"])
        analyze(
            raw,
            output,
            start=row["start"],
            duration=row["duration"],
            title=row["title"],
            credit=credit,
            **opts
        )
        print("Completed", row["key"], flush=True)


if __name__ == "__main__":
    main()
