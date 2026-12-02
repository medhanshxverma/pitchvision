import json
from pathlib import Path
import pytest
import cv2
import numpy as np
from pitchvision.pipeline import grass_surface
from pitchvision.local_server import options


def test_grass_filter_localizes_play_and_excludes_nonfield():
    frame = np.full((160, 320, 3), 25, np.uint8)
    frame[35:140, 40:300] = (35, 130, 50)
    frame[60:70, 80:85] = 255
    m = grass_surface(frame)
    assert m.shape == frame.shape[:2] and m[68, 82] and not m[5, 5]
    assert not grass_surface(np.full_like(frame, 10)).any()
    assert options({"grass_filter": True})["grass_filter"] is True


@pytest.mark.parametrize("name", ["skillcorner", "metrica"])
def test_provider_files_have_valid_frame_clocks_and_provenance(name):
    if not Path("data/external", name + ".json").exists():
        pytest.skip("Run the optional provider importer for this sample")
    d = json.loads(Path("data/external", name + ".json").read_text())
    times = [f["t"] for f in d["frames"]]
    assert times == sorted(set(times)) and times[-1] <= 60
    assert d["url"].startswith("https://") and d["pitch"] == [105, 68]
    assert all(
        len(p) == 5 and p[0] in ("H", "A")
        for f in d["frames"]
        for p in f["players"]
    )
    if name == "skillcorner":
        assert any(not p[4] for f in d["frames"] for p in f["players"])
    else:
        assert d["events"] and all(e["t"] <= 60 for e in d["events"])


def test_reference_counts_and_authentic_observations():
    summary = json.loads(Path("evidence/field_benchmark.json").read_text())
    assert len(summary) >= 4
    for row in summary:
        assert row["num_frames"] == 150
        matched = row["num_objects"] - row["num_misses"]
        assert matched == row["num_predictions"] - row["num_false_positives"]
        assert abs(matched / row["num_objects"] - row["recall"]) < 1e-5
