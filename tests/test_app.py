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
    assert "Sembawang BTO (4-room)" in at.success[0].value
    assert len(at.dataframe) == 3                       # meets / doesn't meet must-haves / all figures (in an expander)
    assert list(at.dataframe[1].value.columns) == ["Option", "Why it fails"]
    assert "Why it fails" not in at.dataframe[0].value.columns


def test_p2_recommends_older_resale():
    at = run("P2")
    assert not at.exception
    assert "including older flats" in at.success[0].value


def test_all_zero_weights_shows_error_not_crash():
    at = run()
    for s in at.sidebar.slider[:3]:
        s.set_value(0.0)
    at.run()
    assert not at.exception and at.error


def test_no_key_shows_notice_not_button(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr("src.llm.ENV_PATH", tmp_path / ".env")
    at = run()
    assert not at.exception and any("OPENROUTER_API_KEY" in i.value for i in at.info)


def test_reset_button_restores_defaults():
    at = run()
    at.sidebar.number_input[0].set_value(9000).run()
    assert at.sidebar.number_input[0].value == 9000
    at.sidebar.button[0].click().run()
    assert at.sidebar.number_input[0].value == 6000


def test_impossible_musts_warns():
    at = run()
    at.sidebar.number_input[1].set_value(0).run()          # savings 0: nothing is affordable
    assert not at.exception and at.warning


def test_discount_default_is_calibrated_value_and_band_shown():
    import yaml
    d = yaml.safe_load(open(Path(APP).parent / "config" / "assumptions.yaml"))["bto_price_discount"]
    at = run()
    assert at.slider(key="disc").value == d["value"]
    assert "$" in at.dataframe[0].value.loc[0, "Estimated price"] and " to " in at.dataframe[0].value.loc[0, "Estimated price"]
    full = at.dataframe[-1].value
    col = next(c for c in full.columns if c.startswith("Price band"))
    assert "33%" in col and "last 12 months" in full.loc[0, "Price basis"]
    assert "only option" in at.success[0].value          # P1: exactly one option passes


def test_tengah_is_selectable():
    at = run()
    assert "TENGAH" in at.sidebar.selectbox(key="town_P1").options
    at.sidebar.selectbox(key="town_P1").set_value("TENGAH").run()
    assert not at.exception


def test_p2_older_resale_shows_cpf_lease_warning():
    at = run("P2")                                        # default youngest age 30; older Bedok lease ~59 years < 65
    table = at.dataframe[0].value
    assert "CPF use reduced" in table.loc[0, "CPF warning"]
    assert any("CPF lease warning" in w.value for w in at.warning)


def test_recommendation_card_and_tabs():
    at = run()
    labels = [m.label for m in at.metric]
    assert labels[:4] == ["Estimated price", "Cash needed", "Monthly payment", "Move in"]
    assert at.metric[0].value == "$403,000" and at.metric[3].value == "34 months"
    assert len(at.tabs) == 3


def test_map_tab_renders_only_when_open():
    at = run()
    assert len(at.get("deck_gl_json_chart")) == 0          # hidden tab: map not built
    at.session_state["main_tabs"] = ":material/view_in_ar: 3D map"
    at.run()
    assert not at.exception
    assert len(at.get("deck_gl_json_chart")) == 1
    assert any("52 resales in 7 orange blocks" in m.value for m in at.markdown)
