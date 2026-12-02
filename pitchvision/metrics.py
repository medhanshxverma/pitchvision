"""All summaries count observed track segments within a single coordinate space."""

import numpy as np
import pandas as pd
from scipy.spatial import ConvexHull, QhullError
from scipy.spatial.distance import cdist

SUMMARY = "segment_id track_id team_id unit observations first_s last_s observed_s coverage missing_intervals distance mean_speed peak_smoothed_speed kmh_peak".split()
TEAM = "frame_id timestamp_seconds segment_id team_id unit people centroid_x centroid_y width depth hull_area".split()
ACTIVITIES = ["stationary", "walking", "jogging", "running", "high-speed running"]


def movement(data, meta, unit="px"):
    use = (
        data.copy()
        if unit == "px"
        else data[data.calibration_valid & data.coordinate_system.eq(unit)].copy()
    )
    xy = ["image_x", "image_y"] if unit == "px" else ["pitch_x", "pitch_y"]
    step = meta["stride"] / meta["prepared"]["fps"]
    use = use.sort_values(["segment_id", "track_id", "frame_id"]).reset_index(drop=True)
    use["x"], use["y"] = use[xy[0]], use[xy[1]]
    for column in (
        "dt",
        "step_distance",
        "speed",
        "smooth_speed",
        "nearest",
        "nearest_teammate",
        "nearest_opponent",
    ):
        use[column] = np.nan
    use["activity"] = pd.Series(index=use.index, dtype="object")
    use["run"] = 0
    result = []
    for (seg, tid), g in use.groupby(["segment_id", "track_id"], sort=False):
        dt = g.timestamp_seconds.diff()
        valid = g.frame_id.diff().eq(meta["stride"]) & dt.gt(0) & dt.le(1.02 * step)
        dist = np.hypot(g.x.diff(), g.y.diff())
        limit = (
            meta.get("speed_limit", 12)
            if unit == "m"
            else (
                np.hypot(meta["prepared"]["width"], meta["prepared"]["height"])
                if unit == "px"
                else 1.0
            )
        )
        valid &= (dist / dt) <= limit
        runs = (~valid).cumsum()
        speed = (dist / dt).where(valid)
        smooth = speed.groupby(runs).transform(
            lambda s: s.rolling(meta.get("smooth_window", 5), min_periods=1).median()
        )
        use.loc[g.index, "run"] = runs
        for col, values in [
            ("dt", dt.where(valid)),
            ("step_distance", dist.where(valid)),
            ("speed", speed),
            ("smooth_speed", smooth),
        ]:
            use.loc[g.index, col] = values
        if unit == "m":
            activity = pd.cut(
                smooth,
                [-np.inf, *meta.get("activity_limits", [0.5, 2, 4, 6]), np.inf],
                labels=ACTIVITIES,
                right=False,
            )
            use.loc[g.index, "activity"] = activity.astype(object)
        elapsed = dt[valid].sum()
        distance = dist[valid].sum() if valid.any() else np.nan
        span = (g.frame_id.iloc[-1] - g.frame_id.iloc[0]) // meta["stride"] + 1
        team = g.team_id[g.team_id.ne("Unknown")].mode()
        result.append(
            [
                seg,
                tid,
                team.iloc[0] if len(team) == 1 else "Unknown",
                unit,
                len(g),
                g.timestamp_seconds.iloc[0],
                g.timestamp_seconds.iloc[-1],
                elapsed,
                len(g) / span,
                int(g.frame_id.diff().gt(meta["stride"]).sum()),
                distance,
                distance / elapsed if elapsed else np.nan,
                smooth.max(),
                smooth.max() * 3.6 if unit == "m" else np.nan,
            ]
        )
    teams = []
    for (seg, frame), g in use.groupby(["segment_id", "frame_id"], sort=False):
        coords = g[["x", "y"]].to_numpy()
        d = cdist(coords, coords)
        np.fill_diagonal(d, np.inf)
        labels = g.team_id.to_numpy()
        known = (labels[:, None] != "Unknown") & (labels[None, :] != "Unknown")
        same = labels[:, None] == labels[None, :]
        for col, eligible in [
            ("nearest", np.ones_like(d, bool)),
            ("nearest_teammate", known & same),
            ("nearest_opponent", known & ~same),
        ]:
            nearest = np.where(eligible, d, np.inf).min(axis=1)
            use.loc[g.index, col] = np.where(np.isfinite(nearest), nearest, np.nan)
        for team, sub in g[g.team_id.ne("Unknown")].groupby("team_id"):
            points = sub[["x", "y"]].to_numpy()
            area = np.nan
            if len(points) >= 3:
                try:
                    area = ConvexHull(points).volume
                except QhullError:
                    pass
            span = (
                np.ptp(points, axis=0)
                if len(points) >= 2 and unit != "px"
                else [np.nan, np.nan]
            )
            teams.append(
                [
                    frame,
                    sub.timestamp_seconds.iloc[0],
                    seg,
                    team,
                    unit,
                    len(sub),
                    *points.mean(0),
                    span[1],
                    span[0],
                    area,
                ]
            )
    if unit != "px" and not use.empty:
        extent = meta["calibration"]["bounds"]
        longitudinal = use.x / extent[0]
        if meta.get("reverse_attack", False):
            longitudinal = 1 - longitudinal
        use["third"] = np.array(["first", "middle", "last"])[
            np.minimum((longitudinal.clip(0, 1) * 3).astype(int), 2)
        ]
        use["channel"] = np.array(["left", "central", "right"])[
            np.minimum((use.y.clip(0, extent[1]) / extent[1] * 3).astype(int), 2)
        ]
    return use, pd.DataFrame(result, columns=SUMMARY), pd.DataFrame(teams, columns=TEAM)


def occupancy(data, bounds, bins=(32, 20)):
    counts, _, _ = np.histogram2d(
        data.x, data.y, bins=bins, range=[[0, bounds[0]], [0, bounds[1]]]
    )
    return counts.T / max(1, counts.sum())


def nearest_edges(frame):
    """Undirected connections to each displayed person's nearest visible neighbor."""
    if len(frame) < 2:
        return []
    xy = frame[["x", "y"]].to_numpy()
    d = cdist(xy, xy)
    np.fill_diagonal(d, np.inf)
    pairs = {tuple(sorted((i, int(j)))) for i, j in enumerate(d.argmin(axis=1))}
    return [(xy[i], xy[j]) for i, j in sorted(pairs)]
