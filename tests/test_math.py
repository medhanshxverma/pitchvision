import numpy as np
import pandas as pd
import pytest

from pitchvision.calibration import Calibration, ViewGuard
from pitchvision.metrics import movement, occupancy
from pitchvision.pipeline import COLUMNS, device_for
from pitchvision.tracking import Jerseys, ground

META = dict(
    stride=1,
    prepared=dict(fps=2, width=100, height=100),
    calibration=dict(bounds=[100, 100]),
)


def obs(frame, tid, x, y, team="A", time=None, unit="m"):
    return [
        frame,
        frame / 2 if time is None else time,
        0,
        tid,
        team,
        "person",
        0.9,
        x - 1,
        y - 3,
        x + 1,
        y,
        x,
        y,
        x,
        y,
        unit,
        unit == "m",
        True,
    ]


def data(*rows):
    return pd.DataFrame(rows, columns=COLUMNS)


def spec():
    return dict(
        image_size=[100, 100],
        image_points=[[0, 0], [100, 0], [100, 100], [0, 100]],
        pitch_points=[[0, 0], [10, 0], [10, 5], [0, 5]],
        unit="m",
        bounds=[10, 5],
        dimension_source="Known synthetic rectangle",
    )


def test_ground_contact():
    assert ground([4, 7, 8, 16]) == (6, 16)


def test_speed_and_distance():
    pts, s, _ = movement(data(obs(0, 1, 0, 0), obs(1, 1, 3, 4)), META, "m")
    assert s.distance[0] == 5 and s.mean_speed[0] == 10 and s.kmh_peak[0] == 36
    assert pts.activity.iloc[-1] == "high-speed running"


def test_gap_and_coverage():
    pts, s, _ = movement(
        data(obs(0, 1, 0, 0), obs(1, 1, 1, 0), obs(4, 1, 7, 0)), META, "m"
    )
    assert (
        s.distance[0] == 1
        and s.observed_s[0] == 0.5
        and s.coverage[0] == 0.6
        and s.missing_intervals[0] == 1
    )
    assert np.isnan(pts.speed.iloc[-1])


@pytest.mark.parametrize("time", [0, -1])
def test_bad_timestamp(time):
    _, s, _ = movement(data(obs(0, 1, 0, 0), obs(1, 1, 1, 0, time=time)), META, "m")
    assert np.isnan(s.distance[0]) and s.observed_s[0] == 0


def test_speed_outlier():
    _, s, _ = movement(data(obs(0, 1, 0, 0), obs(1, 1, 50, 0)), META, "m")
    assert np.isnan(s.distance[0])


def test_uncalibrated():
    d = data(obs(0, 1, 0, 0, unit="px"))
    assert movement(d, META, "m")[1].empty
    assert movement(d, META)[1].kmh_peak.isna().all()


def test_spacing_and_shape():
    pts, _, t = movement(
        data(
            obs(0, 1, 0, 0), obs(0, 2, 3, 0), obs(0, 3, 0, 4), obs(0, 4, 0, 1, team="B")
        ),
        META,
        "m",
    )
    a = t[t.team_id == "A"].iloc[0]
    assert (a.width, a.depth, a.hull_area) == (4, 3, 6)
    assert np.allclose([a.centroid_x, a.centroid_y], [1, 4 / 3])
    assert pts.loc[0, ["nearest", "nearest_teammate", "nearest_opponent"]].tolist() == [
        1,
        3,
        1,
    ]


def test_single_person():
    pts, _, t = movement(data(obs(0, 1, 0, 0)), META, "m")
    assert np.isnan(pts.nearest.iloc[0]) and np.isnan(t.hull_area.iloc[0])


def test_empty():
    pts, s, t = movement(data(), META)
    assert s.empty and t.empty and occupancy(pts, [100, 100]).sum() == 0


def test_occupancy():
    pts, _, _ = movement(
        data(obs(0, 1, 10, 10), obs(1, 1, 11, 10), obs(2, 1, 85, 90)), META
    )
    grid = occupancy(pts, [100, 100], (2, 2))
    assert np.allclose(grid, [[2 / 3, 0], [0, 1 / 3]])


def test_projection():
    c = Calibration(spec(), (100, 100))
    assert np.allclose(c.map([50, 50]), [5, 2.5])
    assert c.fit_rmse_px < 1e-8 and c.map([110, 50]) is None


@pytest.mark.parametrize(
    "key,value",
    [
        ("image_points", [[0, 0], [1, 0], [2, 0], [3, 0]]),
        ("image_size", [90, 90]),
        ("unit", "feet"),
        ("dimension_source", ""),
        ("bounds", [0, 5]),
    ],
)
def test_invalid_calibration(key, value):
    s = spec()
    s[key] = value
    with pytest.raises(ValueError):
        Calibration(s, (100, 100))


def test_view_guard():
    ref = np.random.default_rng(9).integers(0, 255, (270, 480, 3), dtype=np.uint8)
    guard = ViewGuard(ref)
    assert guard.stable(ref) and not guard.stable(np.roll(ref, 12, axis=1))


def test_jersey_requires_evidence():
    f = np.zeros((30, 20, 3), np.uint8)
    f[:, :, 2] = 255
    j = Jerseys(["ff0000", "0000ff"])
    assert [j.label(1, f, [0, 0, 20, 30]) for _ in range(3)] == [
        "Unknown",
        "Unknown",
        "A",
    ]


def test_unknown_device():
    with pytest.raises(ValueError):
        device_for("missing")


def test_zones_reverse():
    pts, _, _ = movement(data(obs(0, 1, 3, 4)), dict(META, reverse_attack=True), "m")
    assert pts.iloc[0].third == "last" and pts.iloc[0].channel == "left"
