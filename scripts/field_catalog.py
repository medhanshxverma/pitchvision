"""Refresh acquired-asset inventory without adding duplicate source hashes."""

import json
from pathlib import Path


def update():
    dest = Path("data/source_manifest.json")
    sources = json.loads(dest.read_text())
    rows = json.loads(Path("data/field_manifest.json").read_text())
    sources = [s for s in sources if s.get("edition") != "field"]
    for row in rows:
        other = next((s for s in sources if s["sha256"] == row["sha256"]), None)
        if other:
            if other.get("edition") == "field":
                other["excerpts"].append(row["key"])
            continue
        run = Path("outputs") / ("field_" + row["key"]) / "metadata.json"
        if not run.exists():
            continue
        r = json.loads(run.read_text())
        sources.append(
            dict(
                edition="field",
                id=row["key"],
                title=row["source_title"],
                creator=row["creator"],
                source_url=row["source_url"],
                download_url=row["download_url"],
                sha256=row["sha256"],
                acquired_utc="2026-12-02",
                license=row["license"],
                license_url=row["license_url"],
                attribution=r["credit"],
                public_demo=True,
                modification=True,
                original_filename=row["raw_filename"],
                source_metadata=r["source_metadata"],
                camera=row["category"],
                excerpts=[row["key"]],
                member=row.get("member"),
                zip_scope=(
                    "Source media, reference table and analyzed excerpt"
                    if row.get("dataset")
                    else "Prepared excerpt and annotated derivative"
                ),
                calibration_suitability="Uncalibrated camera pixels",
                processing=row["changes"],
            )
        )
    dest.write_text(json.dumps(sources, indent=2) + "\n")


if __name__ == "__main__":
    update()
