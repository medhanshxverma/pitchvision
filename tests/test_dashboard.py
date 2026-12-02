from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_dashboard_navigation(monkeypatch):
    monkeypatch.chdir(ROOT)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90).run()
    assert not app.exception
    if not (ROOT / "outputs/demo_tracking").exists():
        pytest.skip("Real demo bundle unavailable")
    for page in [
        "Player analytics",
        "Tactical analysis",
        "Reports and exports",
        "Methodology",
        "Video analysis",
    ]:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, page
    app.sidebar.selectbox[0].set_value("outputs/synthetic_fixture").run()
    app.sidebar.radio[0].set_value("Player analytics").run()
    assert not app.exception
