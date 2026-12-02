"""Retrieve the exact TeamTrack v6 evaluation inputs. Requires the research extra."""
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

def main():
    import kagglehub
    dest = Path("data/teamtrack")
    manifest = json.loads(Path("data/field_manifest.json").read_text())
    import csv
    with Path("docs/publication/archive-audit.csv").open() as f:
        audit = {r["original_path"]: r["original_sha256"] for r in csv.DictReader(f)}
    for row in manifest:
        if not row.get("dataset"):
            continue
        parent = row["member"].rsplit("/", 1)[0]
        for suffix, member in [(".gt.txt","gt/gt.txt"), (".ini","seqinfo.ini"), (".mp4","img1.mp4")]:
            target = dest / (row["key"] + suffix)
            expected = audit[target.as_posix()]
            if target.exists():
                if hashlib.sha256(target.read_bytes()).hexdigest() != expected:
                    raise ValueError(f"Existing file differs: {target}")
                continue
            source = Path(kagglehub.dataset_download(row["dataset"], path=parent+"/"+member))
            data = source.read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"Upstream file differs: {member}")
            with NamedTemporaryFile(dir=dest, delete=False) as f:
                f.write(data)
            Path(f.name).replace(target)
            print("Verified", target)
if __name__ == "__main__":
    main()
