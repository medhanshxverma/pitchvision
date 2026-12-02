"""Verified public renditions. Resume .part files only on matching HTTP ranges."""

import argparse
import json
import subprocess
from pathlib import Path

from pitchvision.media import probe, sha256, verify


def fetch(item, directory):
    directory.mkdir(exist_ok=True, parents=True)
    dest = directory / item["original_filename"]
    if dest.exists() and sha256(dest) == item["sha256"]:
        return "verified existing", dest
    partial = dest.with_suffix(dest.suffix + ".part")
    offset = partial.stat().st_size if partial.exists() else 0
    if offset == item["bytes"] and sha256(partial) == item["sha256"]:
        verify(partial)
        partial.replace(dest)
        return "verified complete partial", dest
    if offset >= item["bytes"]:
        partial.unlink(missing_ok=True)
        offset = 0
    # curl handles HTTP redirects, Content-Range negotiation and interrupted streams.
    cmd = [
        "curl",
        "--fail",
        "--location",
        "--silent",
        "--show-error",
        "--connect-timeout",
        "20",
        "--max-time",
        "600",
        "--output",
        str(partial),
    ]
    result = subprocess.run(
        [*cmd, *(["--continue-at", "-"] if offset else []), item["download_url"]]
    )
    if offset and result.returncode == 33:  # server serves whole files only
        partial.unlink(missing_ok=True)
        subprocess.run([*cmd, item["download_url"]], check=True)
    else:
        result.check_returncode()
    if sha256(partial) != item["sha256"]:
        partial.unlink()
        raise ValueError(
            "Digest mismatch. Review the source before accepting changed media."
        )
    verify(partial)
    partial.replace(dest)
    return "downloaded", dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--field", action="store_true", help="Acquire Field Edition sources by clip key")
    parser.add_argument("--id", action="append")
    parser.add_argument("--directory", type=Path, default=Path("data/footage/raw"))
    args = parser.parse_args()
    if args.field:
        import sys
        cmd=[sys.executable, "-m", "scripts.process_field", "--acquire-only", "--raw",str(args.directory)]
        if args.id:cmd.extend(["--only",*args.id])
        raise SystemExit(subprocess.run(cmd).returncode)
    items = json.loads(Path("data/commons_manifest.json").read_text())
    chosen = [x for x in items if not args.id or x["id"] in args.id]
    if not chosen or args.id and set(args.id) - {x["id"] for x in chosen}:
        parser.error("Unknown source ID")
    errors = []
    for item in chosen:
        try:
            status, path = fetch(item, args.directory)
            receipt = {
                k: item[k]
                for k in ("id", "creator", "license", "license_url", "source_url")
            }
            receipt.update(file=path.name, sha256=sha256(path), metadata=probe(path))
            receipts = args.directory / "receipts"
            receipts.mkdir(exist_ok=True)
            target = receipts / (path.stem + ".json")
            target.write_text(json.dumps(receipt, indent=2))
            print(status, path)
        except Exception as exc:
            errors.append(f"{item['id']}: {exc}")
    if errors:
        raise SystemExit("\n".join(errors))
