"""Read published provider schemas. Positions use a normalized, top-left pitch origin."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path


def xy(x, y):
    try:
        pair = [float(x), float(y)]
        return [round(v, 5) for v in pair] if all(map(math.isfinite, pair)) else None
    except (ValueError, TypeError):
        return None


def metrica(home, away, events, seconds=60):
    merged = {}
    for side, path in [("H", home), ("A", away)]:
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = csv.reader(f)
            next(rows)
            next(rows)
            headers = next(rows)
            for r in rows:
                t = float(r[2])
                if t > seconds:
                    break
                frame = int(r[1])
                if (frame - 1) % 5:
                    continue
                sample = merged.setdefault(
                    frame, dict(t=t, frame=frame, players=[], ball=None)
                )
                for col in range(3, len(headers) - 1, 2):
                    pos = xy(*r[col : col + 2])
                    if pos and headers[col] == "Ball":
                        sample["ball"] = pos
                    elif pos and headers[col]:
                        sample["players"].append(
                            [side, headers[col].removeprefix("Player"), *pos, True]
                        )
    with events.open(encoding="utf-8-sig", newline="") as f:
        feed = [
            dict(
                t=float(r["Start Time [s]"]),
                frame=int(r["Start Frame"]),
                side=r["Team"],
                label=" ".join(
                    filter(None, [r["Type"], r["Subtype"], r["From"], r["To"]])
                ),
            )
            for r in csv.DictReader(f)
            if int(r["Period"]) == 1 and float(r["Start Time [s]"]) <= seconds
        ]
    return dict(
        title="Sample Game 1",
        provider="Metrica Sports",
        url="https://github.com/metrica-sports/sample-data",
        teams=["Home", "Away"],
        pitch=[105, 68],
        frames=list(merged.values()),
        events=feed,
    )


def skillcorner(meta, tracking, seconds=60):
    match = json.loads(meta.read_text())
    roster = {
        p["id"]: (
            "H" if p["team_id"] == match["home_team"]["id"] else "A",
            str(p["number"]),
        )
        for p in match["players"]
    }
    length, width = match["pitch_length"], match["pitch_width"]

    def norm(obj):
        pos = xy(obj.get("x"), obj.get("y"))
        return xy(0.5 + pos[0] / length, 0.5 - pos[1] / width) if pos else None

    frames = []
    with tracking.open() as f:
        for line in f:
            r = json.loads(line)
            if r["period"] != 1 or not r["timestamp"]:
                continue
            h, m, s = map(float, r["timestamp"].split(":"))
            t = 3600 * h + 60 * m + s
            if t > seconds:
                break
            if r["frame"] % 2:
                continue
            ps = []
            for p in r["player_data"]:
                pos = norm(p)
                if pos and p["player_id"] in roster:
                    ps.append([*roster[p["player_id"]], *pos, bool(p["is_detected"])])
            frames.append(
                dict(frame=r["frame"], t=t, players=ps, ball=norm(r["ball_data"]))
            )
    return dict(
        title=match["home_team"]["short_name"]
        + " v "
        + match["away_team"]["short_name"],
        provider="SkillCorner",
        url="https://github.com/SkillCorner/opendata",
        pitch=[length, width],
        teams=[match["home_team"]["short_name"], match["away_team"]["short_name"]],
        frames=frames,
        events=[],
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("provider", choices=["metrica", "skillcorner"])
    p.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="Home Away Events CSVs, or match JSON and tracking JSONL",
    )
    p.add_argument("--seconds", type=float, default=60)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if a.seconds <= 0 or len(a.inputs) != (3 if a.provider == "metrica" else 2):
        p.error("Check duration and number of provider files")
    result = (metrica if a.provider == "metrica" else skillcorner)(
        *a.inputs, seconds=a.seconds
    )
    if not result["frames"]:
        p.error("No first-period positions in the selected window")
    a.output.write_text(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
