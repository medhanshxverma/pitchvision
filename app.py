import json
import tempfile
import uuid
from pathlib import Path

import pandas as pd
import streamlit as st

from pitchvision.charts import spatial
from pitchvision.dashboard import catalog, load_run
from pitchvision.media import ffmpeg, sha256
from pitchvision.metrics import movement

st.set_page_config(
    page_title="PitchVision | Match analysis", layout="wide", page_icon="⚽"
)
st.markdown(
    """<style>.block-container{padding-top:2.4rem;max-width:1440px}h1,h2,h3{letter-spacing:-.035em}
[data-testid="stMetric"]{background:#142724;border:1px solid #274039;padding:12px 16px;border-radius:10px}
[data-testid="stSidebar"]{border-right:1px solid #284037}div[data-testid="stCaptionContainer"]{color:#b1c5be}
</style>""",
    unsafe_allow_html=True,
)
st.sidebar.title("PitchVision")
st.sidebar.caption("Soccer video analysis")
paths = catalog()
if not paths:
    st.error("No completed analysis found. Unzip the built-in outputs beside app.py.")
    st.stop()
names = {str(p): json.loads((p / "metadata.json").read_text())["title"] for p in paths}
if "pending" in st.session_state:
    st.session_state["analysis"] = st.session_state.pop("pending")
path = Path(
    st.sidebar.selectbox("Analysis", list(names), format_func=names.get, key="analysis")
)
page = st.sidebar.radio(
    "Workspace",
    [
        "Overview",
        "Video analysis",
        "Player analytics",
        "Tactical analysis",
        "Reports and exports",
        "Methodology",
    ],
)
meta, observations, summaries, teams = load_run(
    str(path), (path / "metadata.json").stat().st_mtime_ns
)
raw = observations[observations.unit == "px"]
st.sidebar.divider()
st.sidebar.caption(f"{meta['kind'].upper()}  /  {meta['model']}  /  {meta['tracker']}")
st.title(meta["title"] if page == "Overview" else page)
st.caption(meta.get("credit", ""))


def filter_view(data):
    units = list(summaries.unit.unique()) or ["px"]
    unit = st.selectbox(
        "Coordinates",
        units,
        index=len(units) - 1,
        format_func=lambda x: {
            "px": "Image · pixels",
            "normalized": "Midfield window · normalized",
            "m": "Pitch · meters",
        }[x],
    )
    use = data[data.unit == unit]
    bounds = (
        (meta["prepared"]["width"], meta["prepared"]["height"])
        if unit == "px"
        else meta["calibration"]["bounds"]
    )
    tmax = float(meta["prepared"]["duration"])
    times = st.slider("Time window (seconds)", 0.0, tmax, (0.0, tmax), step=0.05)
    team = st.multiselect(
        "Jersey group",
        sorted(use.team_id.unique()),
        default=sorted(use.team_id.unique()),
    )
    return (
        use[use.timestamp_seconds.between(*times) & use.team_id.isin(team)],
        bounds,
        unit,
    )


if page == "Overview":
    cols = st.columns(4)
    for c, name, value in zip(
        cols,
        ["Analyzed frames", "Track segments", "Position records", "Clip length"],
        [
            meta["frames_analyzed"],
            meta["track_segments"],
            meta["observations"],
            f"{meta['prepared']['duration']:.1f} s",
        ],
    ):
        c.metric(name, value)
    left, right = st.columns([1.7, 1])
    with left:
        st.subheader("Tracking replay")
        if (path / "annotated.mp4").exists():
            st.video(str(path / "annotated.mp4"))
        else:
            st.image(
                str(
                    path
                    / (
                        "trajectories_m.png"
                        if meta["kind"] == "synthetic"
                        else "trajectories_px.png"
                    )
                )
            )
    with right:
        st.subheader("Track coverage")
        s = summaries[summaries.unit.eq("px")].nlargest(6, "observations")
        st.dataframe(
            s[["segment_id", "track_id", "observations", "coverage"]],
            hide_index=True,
            width="stretch",
            column_config={"coverage": st.column_config.NumberColumn(format="%.2f")},
        )
        st.caption(
            "Coverage counts sampled frames between a track's first and last sightings. One person can receive several IDs."
        )
    st.caption(
        "Choose Video analysis to compare the original clip, analyze an upload or mark calibration landmarks."
    )

elif page == "Video analysis":
    if (path / "original.mp4").exists():
        a, b = st.columns(2)
        a.subheader("Source clip")
        a.video(str(path / "original.mp4"))
        b.subheader("With tracking")
        b.video(str(path / "annotated.mp4"))
    with st.expander("Run settings and timing"):
        st.json(meta)
    st.subheader("Analyze a video")
    video = st.file_uploader("Match footage", type=["mp4", "mov", "avi", "webm", "mkv"])
    a, b, c = st.columns(3)
    model = a.selectbox("Detector", ["yolov8n", "yolov8s"])
    tracker = b.selectbox("Tracker", ["bytetrack.yaml", "botsort.yaml"])
    device = c.selectbox("Device", ["cpu", "auto", "mps", "cuda"])
    a, b, c = st.columns(3)
    start = a.number_input("Start (seconds)", min_value=0.0, value=0.0)
    duration = b.number_input("Segment length (seconds)", 1.0, 180.0, 12.0)
    conf = c.slider("Detection confidence", 0.01, 0.95, 0.12)
    a, b, c = st.columns(3)
    width = a.selectbox("Maximum video width", [960, 1280, 1920], 1)
    imgsz = b.selectbox("Inference size", [640, 960, 1280], 1)
    fps = c.selectbox("Analysis FPS", [6, 8, 12, 24], 2)
    tile = st.checkbox("Use six overlapping tiles (ByteTrack)")
    marks = st.multiselect(
        "Video overlays",
        ["boxes", "ids", "clock", "trails", "confidence"],
        default=["boxes", "ids", "clock", "trails"],
    )
    assign = st.checkbox("Estimate jersey groups from reference colors")
    jerseys = (
        [st.color_picker("Jersey A", "#c12222"), st.color_picker("Jersey B", "#e3d579")]
        if assign
        else None
    )
    cal_on = st.checkbox("Calibrate a stable camera segment")
    points = None
    if video and cal_on:
        from pitchvision.media import prepare

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / ("input" + Path(video.name).suffix)
            src.write_bytes(video.getbuffer())
            preview = Path(tmp) / "preview.mp4"
            info = prepare(src, preview, start, 1, width, fps)
            jpg = Path(tmp) / "frame.jpg"
            ffmpeg(["-i", preview, "-frames:v", "1", jpg])
            import streamlit.components.v1 as components

            from pitchvision.landmarks import picker

            components.html(picker(jpg.read_bytes()), height=405)
            st.caption(
                f"Frame origin is top left. Full resolution {info['width']} × {info['height']} pixels."
            )
            digest = sha256(src)
        st.caption(
            "Enter corresponding image and pitch positions. Use at least four distinct landmarks. Add surveyed dimensions for meter output."
        )
        point_widget = f"points_{digest[:12]}_{start}_{width}"
        points = st.data_editor(
            pd.DataFrame(
                [[None] * 4 for _ in range(4)],
                columns=["image_x", "image_y", "pitch_x", "pitch_y"],
                dtype=float,
            ),
            num_rows="dynamic",
            key=point_widget,
        )
        unit = st.radio("Pitch units", ["normalized", "m"], horizontal=True)
        a, b = st.columns(2)
        length = a.number_input(
            "Longitudinal extent",
            min_value=0.01,
            value=1.0 if unit == "normalized" else 105.0,
            key="length_" + unit,
        )
        breadth = b.number_input(
            "Lateral extent",
            min_value=0.01,
            value=1.0 if unit == "normalized" else 68.0,
            key="breadth_" + unit,
        )
        provenance = st.text_input("Dimension source or landmark description")
    if st.button("Run analysis", type="primary", disabled=video is None):
        from pitchvision.pipeline import analyze

        try:
            cal = None
            if cal_on:
                table = points.dropna()
                cal = dict(
                    image_size=[info["width"], info["height"]],
                    image_points=table.iloc[:, :2].values.tolist(),
                    pitch_points=table.iloc[:, 2:].values.tolist(),
                    start=start,
                    source_sha256=digest,
                    bounds=[length, breadth],
                    unit=unit,
                    dimension_source=provenance,
                )
            dest = Path("local_runs") / uuid.uuid4().hex
            with tempfile.TemporaryDirectory() as tmp:
                src = Path(tmp) / ("upload" + Path(video.name).suffix)
                src.write_bytes(video.getbuffer())
                weight = Path("models") / (model + ".pt")
                progress = st.progress(0.0)
                analyze(
                    src,
                    dest,
                    model=str(weight) if weight.exists() else model + ".pt",
                    tracker=tracker,
                    device=device,
                    width=width,
                    imgsz=imgsz,
                    fps=fps,
                    start=start,
                    duration=duration,
                    conf=conf,
                    tiled=tile,
                    jerseys=jerseys,
                    calibration=cal,
                    overlays=marks,
                    progress=progress.progress,
                    title=Path(video.name).stem,
                )
            st.session_state["pending"] = str(dest)
            st.rerun()
        except Exception as exc:
            st.error(str(exc))

elif page == "Player analytics":
    use, bounds, unit = filter_view(observations)
    if use.empty:
        st.info("No observations in this selection.")
        st.stop()
    pairs = list(
        use.groupby(["segment_id", "track_id"])
        .size()
        .sort_values(ascending=False)
        .index
    )
    chosen = st.multiselect(
        "Track segments",
        pairs,
        default=pairs[:1],
        format_func=lambda p: f"Segment {p[0]} · ID {p[1]}",
    )
    selected = use[use.set_index(["segment_id", "track_id"]).index.isin(chosen)].copy()
    if selected.empty:
        st.info("Select at least one track.")
        st.stop()
    # Recompute edges after filtering. Never count an edge entering from outside the window.
    pts, summary, _ = movement(selected, meta, unit)
    st.dataframe(summary, hide_index=True, width="stretch")
    a, b = st.columns(2)
    a.subheader("Movement paths")
    a.plotly_chart(spatial(pts, bounds, unit), width="stretch")
    b.subheader("Occupancy")
    b.plotly_chart(spatial(pts, bounds, unit, heat=True), width="stretch")
    st.caption(
        "Occupancy is the share of observed positions in each cell. Observed seconds sum only accepted consecutive intervals."
    )
    if unit == "m":
        st.subheader("Activity time (seconds)")
        st.bar_chart(pts.groupby("activity").dt.sum())
    elif unit == "px":
        st.caption("Camera movement contributes to pixel speed and distance.")

elif page == "Tactical analysis":
    use, bounds, unit = filter_view(observations)
    if use.empty:
        st.info("No observations in this selection.")
        st.stop()
    frame = st.select_slider(
        "Frame",
        options=sorted(use.frame_id.unique()),
        format_func=lambda k: f"{k} · {k / meta['prepared']['fps']:.2f} s",
    )
    a, b = st.columns([1.4, 1])
    a.plotly_chart(spatial(use, bounds, unit, frame=frame), width="stretch")
    b.subheader("Visible spacing")
    b.dataframe(
        use[use.frame_id.eq(frame)][
            ["track_id", "team_id", "nearest", "nearest_teammate", "nearest_opponent"]
        ],
        hide_index=True,
        width="stretch",
    )
    st.caption(
        "Distances use all eligible people visible in that frame. Filtering a jersey group changes the display; neighbors remain those observed at analysis time."
    )
    st.subheader("Visible team shape")
    t = teams[
        teams.unit.eq(unit)
        & teams.frame_id.eq(frame)
        & teams.team_id.isin(use.team_id.unique())
    ]
    if t.empty:
        st.info("No estimated team groups for this frame.")
    else:
        st.dataframe(t, hide_index=True, width="stretch")
    if unit != "px" and "third" in use:
        st.subheader("Zone observations")
        st.dataframe(
            use.groupby(["third", "channel"])
            .size()
            .rename("observations")
            .reset_index(),
            hide_index=True,
        )
    if meta.get("calibration"):
        st.caption(
            meta["calibration"].get(
                "scope", "Pitch-coordinate bounds from supplied landmarks."
            )
        )
    else:
        st.caption(
            "Image-space view. Field dimensions and a stable calibration are required for physical spacing."
        )

elif page == "Reports and exports":
    st.subheader("Analysis files")
    for p in sorted(path.iterdir()):
        if (
            p.suffix in [".csv", ".json", ".mp4", ".png", ".html", ".log"]
            and p.name != "original.mp4"
        ):
            st.download_button(
                p.name, data=p.read_bytes(), file_name=p.name, key=str(p)
            )
else:
    st.markdown(Path("docs/methodology.md").read_text())
    with st.expander("Footage credits"):
        st.markdown(Path("docs/data_sources.md").read_text())
