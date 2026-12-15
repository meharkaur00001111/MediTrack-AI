from streamlit.testing.v1 import AppTest
from pathlib import Path

def test_dashboard_renders_without_uncaught_exceptions():
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == "MediTrack AI"
    app.sidebar.radio[0].set_value("Model Performance").run()
    assert not app.exception
    assert app.dataframe
