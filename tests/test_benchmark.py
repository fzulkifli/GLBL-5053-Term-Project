"""Stage 3 checkpoint tests for src/benchmark.py (and the lease filter in comparables).

Unit tests use hand-made price lists whose median and quartiles are computed by hand
(test fixtures, not real data). Integration tests recompute from the processed CSV.
"""
import pandas as pd
import pytest

from src import benchmark as bm
from src import comparables as comp

CFG = {
    "min_comparables": 3,
    "lease_matched_min_years": 80,
    "ladder": [{"name": "tight", "months": 12, "area_tolerance": None, "towns": "same", "confidence": "high"}],
    "neighbours": {},
}


def sales(prices, lease_years=70, town="A"):
    return pd.DataFrame([
        dict(month=pd.Timestamp("2026-10-01"), town=town, flat_type="4 ROOM", floor_area_sqm=90,
             resale_price=p, remaining_lease_months=ly * 12)
        for p, ly in zip(prices, lease_years if isinstance(lease_years, list) else [lease_years] * len(prices))
    ])


def test_hand_computed_odd_count():
    # 100..500: median 300; linear-interpolated Q1 = 200, Q3 = 400
    b = bm.benchmark(sales([300, 100, 500, 200, 400]), "A", "4 room", 90, CFG).all_leases
    assert (b.median, b.q1, b.q3, b.n) == (300, 200, 400, 5)


def test_hand_computed_even_count():
    # 100,200,300,400: median 250; Q1 at position 0.75 -> 175; Q3 at position 2.25 -> 325
    b = bm.benchmark(sales([400, 100, 300, 200]), "A", "4 ROOM", 90, CFG).all_leases
    assert (b.median, b.q1, b.q3) == (250, 175, 325)


def test_lease_matched_uses_only_more_than_threshold_and_gap_is_reported():
    # lease years: 100/200/300 at 70y, 400/500/600 at 90y, 700 at exactly 80y (excluded: must be > 80)
    df = sales([100, 200, 300, 400, 500, 600, 700], lease_years=[70, 70, 70, 90, 90, 90, 80])
    r = bm.benchmark(df, "A", "4 ROOM", 90, CFG)
    assert r.all_leases.median == 400 and r.all_leases.n == 7
    assert (r.lease_matched.median, r.lease_matched.n) == (500, 3)
    assert r.gap_abs == 100 and r.gap_pct == pytest.approx(0.25)
    assert r.all_leases.label == "resale-equivalent, lease-unadjusted"
    assert "80" in r.lease_matched.label


def test_flat_model_limitation_note_is_attached():
    r = bm.benchmark(sales([100, 200, 300]), "A", "4 ROOM", 90, CFG)
    assert r.note == "Benchmark does not control for flat model; older towns may mix very different flat types."


def test_empty_and_insufficient_do_not_invent_numbers():
    r = bm.benchmark(sales([100, 200], lease_years=70), "A", "4 ROOM", 90, CFG)
    assert r.all_leases.confidence == "insufficient" and r.all_leases.n == 2   # flagged, still reported
    assert r.lease_matched.n == 0 and r.lease_matched.median is None
    assert r.gap_abs is None and r.gap_pct is None


def test_lease_filter_in_comparables_applies_at_every_step():
    df = sales([1, 2, 3, 4], lease_years=[79.9, 80.1, 90, 50])
    r = comp.select_comparables(df, "A", "4 ROOM", 90, CFG, min_remaining_lease_years=80)
    assert sorted(r.comparables["resale_price"]) == [2, 3]


# ---- integration against data/processed/resales.csv ----

needs_data = pytest.mark.skipif(not comp.RESALES_PATH.exists(), reason="run `python -m src.clean` first")


@needs_data
def test_real_data_matches_independent_pandas():
    df = comp.load_resales()
    r = bm.benchmark(df, "BEDOK", "4 ROOM", 92)
    x = df[(df.town == "BEDOK") & (df.flat_type == "4 ROOM") & (df.month >= "2025-11-01")
           & ((df.floor_area_sqm - 92).abs() <= 9.2)]
    assert r.all_leases.median == x.resale_price.median() and r.all_leases.n == len(x)
    y = x[x.remaining_lease_months > 960]
    assert r.lease_matched.median == y.resale_price.median() and r.lease_matched.n == len(y)
    assert r.as_of == "2026-10"


@needs_data
def test_real_data_quartiles_are_ordered_and_confidence_present():
    df = comp.load_resales()
    for town, ft, area in [("YISHUN", "4 ROOM", 92), ("GEYLANG", "5 ROOM", 112), ("TENGAH", "4 ROOM", 92)]:
        r = bm.benchmark(df, town, ft, area)
        for b in (r.all_leases, r.lease_matched):
            assert b.confidence in {"high", "medium", "low", "insufficient"}
            if b.n:
                assert b.q1 <= b.median <= b.q3


def test_benchmark_as_of_uses_only_earlier_sales():
    early = sales([100, 200, 300], lease_years=[70, 90, 90]).assign(month=pd.Timestamp("2024-12-01"))
    late = sales([900, 900, 900], lease_years=90)                          # 2026-10, after the cut
    pair = bm.benchmark(pd.concat([early, late]), "A", "4 ROOM", 90,
                        {**CFG, "min_comparables": 1}, as_of="2024-12")
    assert pair.as_of == "2024-12"
    assert (pair.all_leases.median, pair.all_leases.n) == (200, 3)
    assert (pair.lease_matched.median, pair.lease_matched.n) == (250, 2)
