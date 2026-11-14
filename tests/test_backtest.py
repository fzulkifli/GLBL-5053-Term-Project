"""Tests for src/backtest.py (follow-up plan step 2). Synthetic frames only; no real data needed.

AI-generated (Claude Code, Claude Opus 5.5), 2026-11-14.
"""
import numpy as np
import pandas as pd
import pytest

from src import backtest as bt

CFG = {
    "min_comparables": 3,
    "lease_matched_min_years": 80,
    "ladder": [
        {"name": "tight", "months": 12, "area_tolerance": 0.10, "towns": "same", "confidence": "high"},
        {"name": "any-area", "months": 36, "area_tolerance": None, "towns": "same", "confidence": "medium"},
        {"name": "nearby", "months": 36, "area_tolerance": None, "towns": "neighbours", "confidence": "low"},
    ],
    "neighbours": {"NOHIST": ["A"]},
}


def sale(month, price, town="A", lease_years=95, area=93, ft="4 ROOM"):
    return dict(month=pd.Timestamp(month), town=town, flat_type=ft, floor_area_sqm=area, street_name="X ST",
                resale_price=price, remaining_lease_months=lease_years * 12)


def launch(month, project, cls="Standard", town="A", low=300_000, high=400_000, variant=np.nan):
    return dict(launch_month=month, project=project, town_in_data=town, classification=cls, flat_type="4 ROOM",
                variant=variant, est_floor_area_sqm="93", bto_low=low, bto_high=high,
                resale_low=550_000, resale_high=650_000, subsidy_recovery_pct=np.nan)


def resales_100():
    # 100 sales in town A, 2024-01 .. 2025-12, prices 500k..599k; all > 80 years lease
    months = pd.date_range("2024-01-01", periods=24, freq="MS")
    return pd.DataFrame([sale(months[i % 24], 500_000 + i * 1_000) for i in range(100)])


def test_d_mid_arithmetic_exact():
    res = pd.DataFrame([sale("2025-06-01", p) for p in (500_000, 600_000, 700_000)])
    rows = bt.score_rows(pd.DataFrame([launch("2025-07", "P")]), res, CFG)
    r = rows.iloc[0]
    assert r.as_of == "2025-06" and r.lm_median == 600_000
    assert r.d_mid == pytest.approx(1 - 350_000 / 600_000)
    assert r.d_at_low == pytest.approx(0.5) and r.d_at_high == pytest.approx(1 - 400_000 / 600_000)
    assert r.d_hdb == pytest.approx(1 - 350_000 / 600_000)


def test_leakage_assertion_fires_on_late_row():
    frame = pd.DataFrame([sale("2025-06-01", 1), sale("2025-08-01", 2)])
    with pytest.raises(bt.LeakageError):
        bt.assert_no_leakage(frame, "2025-07")
    bt.assert_no_leakage(frame.iloc[:1], "2025-07")   # no error


def test_sales_after_as_of_never_reach_the_benchmark():
    res = pd.DataFrame([sale("2025-06-01", p) for p in (500_000, 600_000, 700_000)])
    late = pd.concat([res, pd.DataFrame([sale("2025-07-01", 9_000_000)] * 5)])   # launch month itself
    a = bt.score_rows(pd.DataFrame([launch("2025-07", "P")]), res, CFG).iloc[0]
    b = bt.score_rows(pd.DataFrame([launch("2025-07", "P")]), late, CFG).iloc[0]
    assert a.lm_median == b.lm_median == 600_000 and a.lm_n == b.lm_n


def test_low_confidence_and_variant_rows_kept_but_not_headline():
    res = resales_100()
    ann = pd.DataFrame([launch("2025-12", "Good"), launch("2025-12", "Far", town="NOHIST"),
                        launch("2025-12", "Balc", variant="balcony")])
    rows = bt.score_rows(ann, res, CFG).set_index("project")
    assert len(rows) == 3
    assert rows.loc["Good", "headline"]
    assert rows.loc["Far", "lm_confidence"] == "low" and not rows.loc["Far", "headline"]
    assert not rows.loc["Balc", "headline"]
    assert bt.run_folds(rows.reset_index()).empty    # one launch only: nothing to calibrate on


def test_12m_variant_uses_only_12_months():
    # 2 recent sales (not enough for tight) and 10 older ones: default ladder falls to the 36-month step,
    # the 12-month variant must not see the older sales
    res = pd.DataFrame([sale("2025-06-01", 900_000), sale("2025-05-01", 900_000)]
                       + [sale("2023-06-01", 400_000)] * 10)
    r = bt.score_rows(pd.DataFrame([launch("2025-07", "P")]), res, CFG).iloc[0]
    assert r.lm_step == "any-area" and r.lm_median == 400_000
    assert r.lm12_n == 2 and r.lm12_median == 900_000
    assert bt.config_12m(CFG)["ladder"][1]["months"] == 12 and CFG["ladder"][1]["months"] == 36


def _fold_rows(absurd_d):
    """Three launches of two Standard rows each; launch 2026-01 gets discount `absurd_d`."""
    rows = []
    for L, d in (("2025-01", 0.30), ("2025-06", 0.40), ("2026-01", absurd_d)):
        for i in range(2):
            rows.append(dict(launch_month=L, project=f"{L}-{i}", classification="Standard", flat_type="4 ROOM",
                             variant="", headline=True, lm_median=600_000, d_mid=d,
                             bto_mid=600_000 * (1 - d), bto_low=600_000 * (1 - d) - 30_000,
                             bto_high=600_000 * (1 - d) + 30_000))
    return pd.DataFrame(rows)


def test_leave_one_out_never_uses_the_held_out_launch():
    a = bt.run_folds(_fold_rows(0.90)).set_index("project")
    b = bt.run_folds(_fold_rows(0.10)).set_index("project")
    # the held-out launch's own discount is calibrated on the other two only: median(0.30, 0.30, 0.40, 0.40)
    assert a.loc["2026-01-0", "calib_discount"] == b.loc["2026-01-0", "calib_discount"] == pytest.approx(0.35)
    # other launches do see it (it is in their training set)
    assert a.loc["2025-01-0", "calib_discount"] != b.loc["2025-01-0", "calib_discount"]


def test_expanding_window_uses_only_earlier_launches():
    f = bt.run_folds(_fold_rows(0.90), mode="expanding").set_index("project")
    assert "2025-01-0" not in f.index                                     # nothing earlier to calibrate on
    assert f.loc["2025-06-0", "calib_discount"] == pytest.approx(0.30)    # only 2025-01
    assert f.loc["2026-01-0", "calib_discount"] == pytest.approx(0.35)


def test_missing_class_falls_back_to_pooled_and_fixed_baseline():
    rows = _fold_rows(0.30)
    rows.loc[rows.launch_month == "2026-01", "classification"] = "Prime"
    f = bt.run_folds(rows).set_index("project")
    assert f.loc["2026-01-0", "calib_source"] == "pooled"
    fixed = bt.run_folds(rows, fixed=0.30)
    assert (fixed.calib_discount == 0.30).all()
    assert fixed.set_index("launch_month").inside_range.groupby(level=0).all().to_dict() == {
        "2025-01": True, "2025-06": False, "2026-01": True}


def test_parse_area_and_prev_month():
    assert bt.parse_area("93") == 93 and bt.parse_area("93-96") == 94.5
    assert bt.prev_month("2025-01") == "2024-12"
