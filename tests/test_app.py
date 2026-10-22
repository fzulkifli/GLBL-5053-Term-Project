"""Stage 7 smoke tests: the Streamlit app runs for each persona without errors and shows the expected top option."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")

TIMEOUT = 120


def run(persona_id=None):
    at = AppTest.from_file(APP, default_timeout=TIMEOUT).run()
    if persona_id:
        at.sidebar.selectbox[0].set_value(persona_id).run()
    return at


def test_default_persona_recommends_bto():
    at = run()
    assert not at.exception
    assert "BTO SBW01 Sembawang" in at.success[0].value


def test_p2_recommends_older_resale():
    at = run("P2")
    assert not at.exception
    assert "older / all leases" in at.success[0].value


def test_all_zero_weights_shows_error_not_crash():
    at = run()
    for s in at.sidebar.slider[:3]:
        s.set_value(0.0)
    at.run()
    assert not at.exception and at.error


def test_impossible_musts_warns():
    at = run()
    at.sidebar.number_input[1].set_value(0).run()          # savings 0: nothing is affordable
    assert not at.exception and at.warning
