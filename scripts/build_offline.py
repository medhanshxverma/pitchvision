"""Package existing outputs for an offline browser, without fetch or a server."""

import json
from pathlib import Path

import pandas as pd

if __name__ == "__main__":
    runs = []
    for path in [
        Path("outputs") / k
        for k in ["demo_tracking", "demo_tactical", "demo_challenging"]
    ]:
        m = json.loads((path / "metadata.json").read_text())
        d = pd.read_csv(path / "observations.csv")
        unit = (
            m["calibration"]["unit"]
            if m.get("calibration") and (d.unit != "px").any()
            else "px"
        )
        d = d[d.unit.eq(unit)]
        records = []
        for p in d.itertuples():
            records.append(
                [
                    int(p.frame_id),
                    f"{p.segment_id}.{p.track_id}",
                    round(p.x, 4),
                    round(p.y, 4),
                    p.team_id,
                    int(p.run),
                ]
            )
        runs.append(
            dict(
                title=m["title"],
                path=path.as_posix(),
                model=m["model"],
                w=m["prepared"]["width"]
                if unit == "px"
                else m["calibration"]["bounds"][0],
                h=m["prepared"]["height"]
                if unit == "px"
                else m["calibration"]["bounds"][1],
                unit=unit,
                frames=m["frames_analyzed"],
                count=m["observations"],
                tracks=m["track_segments"],
                fps=m["prepared"]["fps"],
                step=m["stride"],
                duration=m["prepared"]["duration"],
                records=records,
                credit=m["credit"],
                description={
                    "demo_tracking": "Ground-level camera · training session",
                    "demo_tactical": "Overhead camera · midfield window",
                    "demo_challenging": "Touchline camera · match sequence",
                }[path.name],
            )
        )
    template = Path("assets/offline_template.html").read_text()
    Path("PitchVision-v1.html").write_text(
        template.replace(
            "/*RUN_DATA*/[]",
            json.dumps(runs, separators=(",", ":")).replace("</", "<\\/"),
        )
    )
