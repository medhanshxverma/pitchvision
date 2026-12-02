import json
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import pytest

from pitchvision.dashboard import load_run
from pitchvision.media import probe, verify
from pitchvision.pipeline import COLUMNS, analyze

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", ["demo_tracking", "demo_tactical", "demo_challenging"])
def test_real_analysis_package(name):
    folder = ROOT / "outputs" / name
    if not folder.exists():
        pytest.skip("Requires packaged run assets")
    m, obs, summaries, teams = load_run(
        str(folder), (folder / "metadata.json").stat().st_mtime_ns
    )
    raw = pd.read_csv(folder / "tracks.csv")
    assert list(raw) == COLUMNS and len(raw) == m["observations"] == sum(m["counts"])
    assert not raw.duplicated(["frame_id", "segment_id", "track_id"]).any()
    assert np.allclose((raw.bbox_x1 + raw.bbox_x2) / 2, raw.image_x)
    assert raw.groupby(["segment_id", "track_id"]).size().max() > 1
    assert len(m["counts"]) == m["frames_analyzed"]
    assert len(summaries[summaries.unit == "px"]) == m["track_segments"]
    assert len(obs[obs.unit == "px"]) == len(raw)
    assert np.allclose(raw.timestamp_seconds, raw.frame_id / m["prepared"]["fps"])
    assert raw.observed.all() and raw.confidence.between(0, 1).all()
    assert not raw[~raw.calibration_valid][["pitch_x", "pitch_y"]].notna().any().any()
    if name == "demo_tracking" or (folder / "annotated.mp4").exists():
        assert verify(folder / "annotated.mp4")["codec"] == "h264"
    if name == "demo_tracking" or (folder / "original.mp4").exists():
        assert probe(folder / "original.mp4")["fps"] == m["prepared"]["fps"]
    assert (folder / "report.html").stat().st_size > 1000
    if name == "demo_tactical":
        assert raw.calibration_valid.any() and set(obs.unit) == {"px", "normalized"}
    else:
        assert not raw.calibration_valid.any() and summaries.kmh_peak.isna().all()


def test_actual_new_video_resets_and_stride(tmp_path):
    src = ROOT / "outputs/demo_tracking/original.mp4"
    weight = ROOT / "models/yolov8n.pt"
    if not src.exists() or not weight.exists():
        pytest.skip("Integration needs included model and clip")
    runs = []
    for i in range(2):
        path = tmp_path / str(i)
        analyze(
            src,
            path,
            model=str(weight),
            duration=1,
            width=640,
            imgsz=640,
            fps=8,
            stride=2,
        )
        d = pd.read_csv(path / "tracks.csv")
        assert not d.empty and d.frame_id.isin([0, 2, 4, 6]).all()
        assert probe(path / "annotated.mp4")["fps"] == 4
        runs.append(d)
    pd.testing.assert_frame_equal(runs[0], runs[1])
    assert runs[0].track_id.min() == 1


def test_empty_video_and_atomic_failure(tmp_path):
    bad = tmp_path / "bad.mp4"
    bad.write_bytes(b"invalid video")
    with pytest.raises(Exception):
        analyze(bad, tmp_path / "failed")
    assert not (tmp_path / "failed").exists() and not list(tmp_path.glob(".pending-*"))


def test_no_people(tmp_path):
    weight = ROOT / "models/yolov8n.pt"
    if not weight.exists():
        pytest.skip("Requires weights")
    src = tmp_path / "blank.avi"
    writer = cv2.VideoWriter(str(src), cv2.VideoWriter_fourcc(*"MJPG"), 6, (128, 96))
    for i in range(6):
        writer.write(np.full((96, 128, 3), 0 if i < 3 else 255, np.uint8))
    writer.release()
    path = analyze(
        src, tmp_path / "result", model=str(weight), imgsz=320, fps=6, duration=1
    )
    assert pd.read_csv(path / "tracks.csv").empty
    assert json.loads((path / "metadata.json").read_text())["track_segments"] == 0
    assert json.loads((path / "metadata.json").read_text())["cut_frames"] == [3]
    assert verify(path / "annotated.mp4")["duration"] == 1


def test_refuse_existing(tmp_path):
    with pytest.raises(FileExistsError):
        analyze("missing", tmp_path)
