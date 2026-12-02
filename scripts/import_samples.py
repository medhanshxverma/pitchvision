"""Acquire bounded samples from the official Metrica and SkillCorner repositories."""

import argparse
import csv
import json
import tempfile
from pathlib import Path
import requests
from pitchvision.providers import metrica, skillcorner


def copy_lines(url, dest, stop):
    with requests.get(url, stream=True, timeout=90) as response, dest.open("wb") as f:
        response.raise_for_status()
        for index, line in enumerate(response.iter_lines()):
            if stop(index, line):
                break
            f.write(line + b"\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", default=60, type=float)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 120:
        parser.error("Select a window between 1 and 120 seconds")
    with tempfile.TemporaryDirectory() as temp:
        raw = Path(temp)
        prefix = "https://raw.githubusercontent.com/metrica-sports/sample-data/master/data/Sample_Game_1/Sample_Game_1_"

        def exceeded(n, line):
            return n >= 3 and float(line.split(b",", 3)[2]) > args.seconds + 0.25

        for team in ["Home", "Away"]:
            copy_lines(
                prefix + "RawTrackingData_" + team + "_Team.csv", raw / team, exceeded
            )
        copy_lines(prefix + "RawEventsData.csv", raw / "events", lambda n, l: False)
        data = metrica(raw / "Home", raw / "Away", raw / "events", args.seconds)
        revision = "4340d274572876239c154c90bc507a9b3250a656"
        path = "/data/matches/1874553/1874553_"
        resp = requests.get(
            "https://raw.githubusercontent.com/SkillCorner/opendata/"
            + revision
            + path
            + "match.json",
            timeout=30,
        )
        resp.raise_for_status()
        (raw / "match.json").write_bytes(resp.content)

        def sk_done(n, line):
            r = json.loads(line)
            if not r["timestamp"]:
                return False
            h, m, s = map(float, r["timestamp"].split(":"))
            return h * 3600 + m * 60 + s > args.seconds + 0.2

        copy_lines(
            "https://media.githubusercontent.com/media/SkillCorner/opendata/"
            + revision
            + path
            + "tracking_extrapolated.jsonl",
            raw / "tracking.jsonl",
            sk_done,
        )
        for key, item in [
            ("metrica", data),
            (
                "skillcorner",
                skillcorner(raw / "match.json", raw / "tracking.jsonl", args.seconds),
            ),
        ]:
            payload = json.dumps(item, separators=(",", ":"))
            Path("data/external", key + ".json").write_text(payload)
            Path("web/data", key + ".external.js").write_text(
                "window.PV_EXTERNAL=window.PV_EXTERNAL||{};window.PV_EXTERNAL."
                + key
                + "="
                + payload
                + ";"
            )


if __name__ == "__main__":
    main()
