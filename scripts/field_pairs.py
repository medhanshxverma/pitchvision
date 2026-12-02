import json
from pathlib import Path
import pandas as pd


def main():
    results = json.loads(Path("evidence/field_benchmark.json").read_text())
    pairs = []

    def pair(key, title, sides):
        members = []
        for name, path, score in sides:
            folder = Path(path)
            m = json.loads((folder / "metadata.json").read_text())
            arr = (
                pd.read_csv(folder / "tracks.csv")
                .groupby(["segment_id", "track_id"])
                .size()
            )
            members.append(
                dict(
                    title=name,
                    path=path,
                    observations=m["observations"],
                    segments=m["track_segments"],
                    median=float(arr.median()),
                    coverage=f"{sum(bool(n) for n in m['counts'])/m['frames_analyzed']:.1%}",
                    idf1=score,
                )
            )
        pairs.append(
            dict(
                key=key,
                title=title,
                sides=members,
                fps=m["prepared"]["fps"] / m["stride"],
                duration=m["prepared"]["duration"],
            )
        )

    pair(
        "ground",
        "Ground-level training / association",
        [
            ("Default ByteTrack", "outputs/demo_tracking", "Unavailable"),
            ("Revised BoT-SORT", "outputs/v2_ground", "Unavailable"),
        ],
    )
    for k in ["teamside", "teamlate"]:
        record = next(
            i
            for i in json.loads(Path("data/field_manifest.json").read_text())
            if i["key"] == k
        )
        rows = [i for i in results if i["sequence"] == record["source_title"]]
        if len(rows) == 2:
            pair(
                k,
                record["title"],
                [
                    (
                        r["method"],
                        (
                            "evidence/baselines/" + k
                            if r["method"] == "Full frame"
                            else "outputs/field_" + k
                        ),
                        f"{r['idf1']:.1%}",
                    )
                    for r in rows
                ],
            )
    Path("web/data/field-pairs.js").write_text(
        "window.PV_PAIRS=" + json.dumps(pairs) + ";"
    )


if __name__ == "__main__":
    main()
