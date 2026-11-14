"""Stage 2 checkpoint tests for src/comparables.py.

Unit tests use a hand-made frame (test fixture, not real data) so expected counts
are known by construction. Integration tests recompute expected counts
independently with plain pandas on data/processed/resales.csv.
"""
import pandas as pd
import pytest

from src import comparables as comp

CFG = {
    "min_comparables": 3,
    "ladder": [
        {"name": "tight", "months": 12, "area_tolerance": 0.10, "towns": "same", "confidence": "high"},
        {"name": "wide", "months": 36, "area_tolerance": None, "towns": "same", "confidence": "medium"},
        {"name": "nearby", "months": 36, "area_tolerance": None, "towns": "neighbours", "confidence": "low"},
    ],
    "neighbours": {"A": ["B"], "C": ["B"]},
}


def rows(town, n, month="2026-10-01", area=90, flat_type="4 ROOM"):
    return [dict(month=pd.Timestamp(month), town=town, flat_type=flat_type, floor_area_sqm=area, resale_price=500000)] * n


def frame(*groups):
    return pd.DataFrame([r for g in groups for r in g])


def test_tight_step_wins_when_enough():
    df = frame(rows("A", 3), rows("A", 5, area=120), rows("A", 4, month="2024-01-01"))
    r = comp.select_comparables(df, "A", "4 room", 90, CFG)
    assert (r.step, r.n, r.confidence) == ("tight", 3, "high")      # only 3 within 12m and +-10% area
    assert r.steps_tried == [("tight", 3)]


def test_widens_when_tight_is_sparse():
    df = frame(rows("A", 2), rows("A", 4, month="2024-01-01"))
    r = comp.select_comparables(df, "A", "4 ROOM", 90, CFG)
    assert r.steps_tried == [("tight", 2), ("wide", 6)]
    assert (r.step, r.n, r.confidence) == ("wide", 6, "medium")


def test_neighbours_used_last_and_flagged_low():
    df = frame(rows("A", 1), rows("B", 5))
    r = comp.select_comparables(df, "A", "4 ROOM", 90, CFG)
    assert (r.step, r.n, r.confidence) == ("nearby", 6, "low")
    assert set(r.comparables["town"]) == {"A", "B"} and r.towns_used == ["A", "B"]


def test_town_with_no_history_uses_neighbours():
    df = frame(rows("B", 4))
    r = comp.select_comparables(df, "C", "4 ROOM", 90, CFG)         # C has no rows, like Tengah
    assert (r.step, r.n, r.confidence) == ("nearby", 4, "low")


def test_insufficient_is_flagged_not_hidden():
    df = frame(rows("A", 1), rows("B", 1))
    r = comp.select_comparables(df, "A", "4 ROOM", 90, CFG)
    assert r.confidence == "insufficient" and r.n == 2 and r.step == "nearby"


def test_other_flat_types_never_included():
    df = frame(rows("A", 5, flat_type="3 ROOM"))
    r = comp.select_comparables(df, "A", "4 ROOM", 90, CFG)
    assert r.n == 0 and r.confidence == "insufficient"


def test_no_area_means_no_area_filter():
    df = frame(rows("A", 3, area=60))
    assert comp.select_comparables(df, "A", "4 ROOM", None, CFG).step == "tight"


def test_window_anchored_to_latest_month_not_today():
    df = frame(rows("A", 3, month="2020-12-01"), rows("A", 3, month="2020-01-01"), rows("A", 3, month="2019-12-01"))
    r = comp.select_comparables(df, "A", "4 ROOM", 90, CFG)         # latest = 2020-12: 12m window is 2020-01..2020-12
    assert r.steps_tried[0] == ("tight", 6)                         # 2019-12 excluded


# ---- config and integration ----

def test_config_neighbours_are_valid_towns():
    cfg = comp.load_config()
    towns = set(pd.read_csv(comp.RESALES_PATH)["town"])
    assert set(cfg["neighbours"]) - towns == {"TENGAH"}
    for t, ns in cfg["neighbours"].items():
        assert set(ns) <= towns, (t, set(ns) - towns)


def test_at_most_two_neighbours_chosen_from_candidate_pool():
    cfg = comp.load_config()
    assert set(cfg["neighbours"]) == set(cfg["neighbour_candidates"])
    for t, ns in cfg["neighbours"].items():
        assert 1 <= len(ns) <= 2 and t not in ns
        assert set(ns) <= set(cfg["neighbour_candidates"][t]) or t == "TENGAH"


needs_data = pytest.mark.skipif(not comp.RESALES_PATH.exists(), reason="run `python -m src.clean` first")


@needs_data
def test_real_data_matches_independent_count():
    df = comp.load_resales()
    r = comp.select_comparables(df, "BEDOK", "4 ROOM", 92)
    expected = df[(df.town == "BEDOK") & (df.flat_type == "4 ROOM") & (df.month >= "2025-11-01")
                  & ((df.floor_area_sqm - 92).abs() <= 9.2)]
    assert r.as_of == "2026-10" and r.step == "tight" and r.n == len(expected) >= 30


@needs_data
def test_real_data_tengah_has_no_history_and_falls_back():
    r = comp.select_comparables(comp.load_resales(), "TENGAH", "4 ROOM", 92)
    assert [n for _, n in r.steps_tried[:3]] == [0, 0, 0]
    assert r.step == "nearby" and r.confidence == "low" and "TENGAH" not in set(r.comparables["town"])


@needs_data
def test_real_data_sparse_town_is_widened_or_flagged():
    r = comp.select_comparables(comp.load_resales(), "BUKIT TIMAH", "5 ROOM", 110)
    assert r.confidence in {"medium", "low", "insufficient"} and r.confidence != "high"


def test_street_step_first_then_falls_back():
    cfg = {**CFG, "street_step": {"name": "street", "months": 36, "area_tolerance": None, "confidence": "medium"}}
    df = frame(rows("A", 3), rows("A", 3))
    df["street_name"] = ["X"] * 3 + ["Y"] * 3
    r = comp.select_comparables(df, "A", "4 ROOM", 90, cfg, streets=["x"])
    assert (r.step, r.n, r.confidence) == ("street", 3, "medium")
    r = comp.select_comparables(df, "A", "4 ROOM", 90, cfg, streets=["Z"])          # no sales on Z
    assert r.step == "tight" and r.steps_tried[0] == ("street", 0)
    assert comp.select_comparables(df, "A", "4 ROOM", 90, cfg).steps_tried[0][0] == "tight"   # no streets: unchanged


# --- as_of: point-in-time selection for backtesting (fable_plan.md step 1) ---
def priced(town, n, month, price):
    return [dict(month=pd.Timestamp(month), town=town, flat_type="4 ROOM", floor_area_sqm=90, resale_price=price)] * n


AS_OF_CFG = {"min_comparables": 3, "ladder": [CFG["ladder"][0]], "neighbours": {}}


def test_as_of_drops_later_sales_and_anchors_window():
    df = frame(priced("A", 30, "2024-06-01", 400000), priced("A", 30, "2024-12-01", 450000),
               priced("A", 30, "2025-06-01", 600000))
    r = comp.select_comparables(df, "A", "4 ROOM", 90, AS_OF_CFG, as_of="2024-12")
    assert r.as_of == "2024-12"
    assert r.comparables["month"].max() <= pd.Timestamp("2024-12-01")
    assert r.n == 60                                   # 2024-06 and 2024-12 inside the 12-month window ending 2024-12


def test_as_of_leakage():
    # Later rows exist and would raise n and the price; none may be used.
    df = frame(priced("A", 30, "2024-06-01", 400000), priced("A", 30, "2024-12-01", 450000),
               priced("A", 30, "2025-06-01", 600000))
    r = comp.select_comparables(df, "A", "4 ROOM", 90, AS_OF_CFG, as_of="2024-06")
    assert r.comparables["month"].max() <= pd.Timestamp("2024-06-01")
    assert r.n == 30 and r.comparables["resale_price"].median() == 400000


def test_as_of_none_keeps_latest_month_anchor():
    df = frame(priced("A", 30, "2024-06-01", 400000), priced("A", 30, "2025-06-01", 600000))
    r = comp.select_comparables(df, "A", "4 ROOM", 90, AS_OF_CFG)
    assert r.as_of == "2025-06" and r.n == 30          # 12-month window ending 2025-06 excludes 2024-06
