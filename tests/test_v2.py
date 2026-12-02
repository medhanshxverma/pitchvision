import base64
import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pitchvision.local_server import fingerprint, options
from pitchvision.media import verify
from scripts.process_v2 import RECIPES


@pytest.mark.parametrize("key", [r[0] for r in RECIPES])
def test_frozen_demo_playback_and_exports(key):
    if not Path("web/data/index.js").is_file():
        pytest.skip("Install the Field Edition release packs for archived replay checks")
    d = Path("outputs") / ("v2_" + key)
    m = json.loads((d / "metadata.json").read_text())
    raw = pd.read_csv(d / "tracks.csv")
    payload = json.loads(
        (Path("web/data") / (key + ".js")).read_text().split("=", 1)[1][:-1]
    )
    export = json.loads(
        (Path("web/data") / (key + ".exports.js")).read_text().split("=", 1)[1][:-1]
    )
    for name in export:
        assert (
            gzip.decompress(base64.b64decode(export[name])) == (d / name).read_bytes()
        )
    assert (
        len(payload)
        == len(raw)
        == m["observations"]
        == len(json.loads((d / "tracking.json").read_text()))
    )
    assert np.allclose(raw.frame_id / m["prepared"]["fps"], raw.timestamp_seconds)
    assert not raw.duplicated(["frame_id", "segment_id", "track_id"]).any()
    assert all(len(p) == 19 for p in payload)
    joined = {(p[0], p[1]): p for p in payload}
    for row in raw.itertuples():
        p = joined[(row.frame_id, f"{row.segment_id}:{row.track_id}")]
        assert np.allclose(
            p[2:7], [row.bbox_x1, row.bbox_y1, row.bbox_x2, row.bbox_y2, row.confidence]
        )
    for movie in ["original", "annotated"]:
        info = verify(d / (movie + ".mp4"))
        assert (
            info["codec"] == "h264"
            and abs(info["duration"] - m["prepared"]["duration"]) < 0.11
        )
    if key == "overhead":
        assert m["calibration"]["unit"] == "normalized" and raw.calibration_valid.any()
    else:
        assert raw.pitch_x.isna().all()
    assert len(m["counts"]) == m["frames_analyzed"]
    assert set(raw.team_id) <= set(["A", "B", "Unknown"])
    assert "data:image/jpeg;base64," in (d / "report.html").read_text()


def test_replayed_configurations_match_delivered_results():
    if not Path("web/data/index.js").is_file():
        pytest.skip("Install the Field Edition release packs for archived replay checks")
    cases = json.loads(Path("evidence/experiments.json").read_text())
    for trial, d in [(cases[0], "demo_tracking"), (cases[3], "v2_ground")]:
        exp = pd.read_csv("evidence/trial_" + trial["name"] + ".csv").sort_values(
            ["frame", "id"]
        )
        raw = pd.read_csv("outputs/" + d + "/tracks.csv").sort_values(
            ["frame_id", "track_id"]
        )
        assert np.array_equal(raw[["frame_id", "track_id"]], exp[["frame", "id"]])
        assert np.allclose(
            raw[["bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2"]],
            np.clip(
                exp[["x1", "y1", "x2", "y2"]].to_numpy(),
                [0, 0, 0, 0],
                [1280, 720, 1280, 720],
            ),
            atol=0.002,
        )
        assert trial["segments"] == raw.track_id.nunique()
        assert trial["observations"] == len(raw)
    assert len(cases) == 10


def test_no_appearance_metrics_in_projected_data():
    if not Path("web/data/index.js").is_file():
        pytest.skip("Install the Field Edition release packs for archived replay checks")
    for d in Path("outputs").glob("v2_*"):
        s = pd.read_csv(d / "player_metrics.csv")
        assert s.kmh_peak.isna().all() and "m" not in set(s.unit)


def test_manifest_digest_uniqueness_and_rights():
    all_items = json.loads(Path("data/source_manifest.json").read_text())
    assert len({x["sha256"] for x in all_items}) == len(all_items)
    assert len([x for x in all_items if x.get("edition") != "field"]) == 14
    downloadable = json.loads(Path("data/commons_manifest.json").read_text())
    assert len(downloadable) == 7
    for item in downloadable:
        assert item["download_url"].startswith("https://upload.wikimedia.org/")
        assert item["license"].startswith("CC") and item["creator"]
        assert item["sha256"] in {x["sha256"] for x in all_items}


def test_fingerprints_include_settings_and_weight():
    a = options({})
    b = options({"conf": 0.2})
    assert fingerprint("digest", a) != fingerprint("digest", b)
    assert fingerprint("digest", a) == fingerprint(
        "digest", dict(reversed(list(a.items())))
    )
    assert fingerprint("x", {**a, "weight_hash": "one"}) != fingerprint(
        "x", {**a, "weight_hash": "two"}
    )
    with pytest.raises(ValueError):
        options({"duration": 0})
