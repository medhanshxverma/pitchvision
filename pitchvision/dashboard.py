import json
from pathlib import Path

import pandas as pd
import streamlit as st


@st.cache_data(show_spinner=False)
def load_run(path, stamp):
    directory = Path(path)
    return (
        json.loads((directory / "metadata.json").read_text()),
        pd.read_csv(directory / "observations.csv"),
        pd.read_csv(directory / "player_metrics.csv"),
        pd.read_csv(directory / "team_metrics.csv"),
    )


def catalog():
    roots = [Path("outputs"), Path("local_runs")]
    paths = [
        p.parent
        for root in roots
        for p in root.glob("*/metadata.json")
        if not p.parent.name.startswith(".")
    ]
    return sorted(paths, key=lambda p: (p.name != "demo_tracking", p.name))
