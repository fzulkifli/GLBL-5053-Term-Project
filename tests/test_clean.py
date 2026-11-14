"""Stage 1 checkpoint tests for src/clean.py.

Unit tests use a tiny hand-made frame (test fixture, not real data). The
integration tests run against the frozen raw file and the processed output.
"""
import hashlib
import json

import pandas as pd
import pytest

from src import clean

ROW = dict(
    month="2026-10", town="BEDOK", flat_type="4 ROOM", block="1", street_name="BEDOK ST 1",
    storey_range="07 TO 09", floor_area_sqm="90", flat_model="Improved",
    lease_commence_date="1990", remaining_lease="63 years 05 months", resale_price="500000",
)


def frame(*overrides):
    return pd.DataFrame([{**ROW, **o} for o in overrides])


@pytest.mark.parametrize("text,months", [
    ("50 years 05 months", 605), ("80 years", 960), ("1 year 1 month", 13),
    ("63 years 11 months", 767), ("junk", None), ("", None),
])
def test_parse_remaining_lease(text, months):
    got = clean.parse_remaining_lease(text)
    assert (pd.isna(got) if months is None else got == months)


def test_parse_storey_range():
    assert clean.parse_storey_range("07 TO 09") == (7, 9)
    assert all(pd.isna(x) for x in clean.parse_storey_range("basement"))


def test_window_is_36_months_ending_at_latest():
    raw = frame({"month": "2026-10"}, {"month": "2023-11"}, {"month": "2023-10"}, {"month": "2017-01"})
    out, excl, stats = clean.clean_frame(raw)
    assert sorted(out["month"]) == ["2023-11-01", "2026-10-01"]
    assert stats["window_start"] == "2023-11" and stats["outside_window_rows"] == 2


def test_window_months_parameter():
    raw = frame({"month": "2026-10"}, {"month": "2025-11"}, {"month": "2025-10"}, {"month": "2017-01"})
    out, _, stats = clean.clean_frame(raw, window_months=12)
    assert sorted(out["month"]) == ["2025-11-01", "2026-10-01"] and stats["window_start"] == "2025-11"
    out, _, _ = clean.clean_frame(raw, window_months=120)
    assert len(out) == 4


def test_non_default_window_requires_tag():
    with pytest.raises(SystemExit):        # argparse error: would otherwise overwrite the frozen resales.csv
        clean.main(["--window-months", "120"])


def test_derived_columns():
    out, _, _ = clean.clean_frame(frame({}))
    r = out.iloc[0]
    assert r["remaining_lease_months"] == 63 * 12 + 5
    assert r["storey_mid"] == 8 and "storey_low" not in out.columns and "storey_high" not in out.columns
    assert r["flat_age_at_sale"] == 36
    assert r["price_per_sqm"] == pytest.approx(500000 / 90)


def test_duplicates_flagged_not_removed():
    out, _, stats = clean.clean_frame(frame({}, {}, {"block": "2"}))
    assert len(out) == 3
    assert out["is_exact_duplicate"].tolist().count(True) == 2
    assert stats["duplicate_extra_copies"] == 1


def test_invalid_rows_are_excluded_with_reason_and_accounted_for():
    raw = frame({}, {"resale_price": "0"}, {"floor_area_sqm": "abc", "storey_range": "x"})
    out, excl, stats = clean.clean_frame(raw)
    assert len(out) == 1 and len(excl) == 2
    assert "resale_price" in excl.iloc[0]["reason"]
    assert "floor_area_sqm" in excl.iloc[1]["reason"] and "storey_range" in excl.iloc[1]["reason"]
    assert stats["raw_rows"] == stats["outside_window_rows"] + stats["invalid_rows_in_window"] + stats["window_rows_kept"]


def test_text_is_trimmed():
    out, _, _ = clean.clean_frame(frame({"town": "  BEDOK ", "street_name": "BEDOK   ST 1"}))
    assert out.iloc[0]["town"] == "BEDOK" and out.iloc[0]["street_name"] == "BEDOK ST 1"


# ---- integration: real frozen data and processed output ----

needs_data = pytest.mark.skipif(
    not (clean.RAW_PATH.exists() and (clean.OUT_DIR / "resales.csv").exists()),
    reason="run `python -m src.clean` first",
)


def last_clean_of_frozen_file() -> dict:
    """Latest log entry for the 36-month resales.csv (the log also holds runs with --tag, e.g. resales_full.csv)."""
    rows = [json.loads(l) for l in open(clean.LOG_PATH) if '"event": "cleaned"' in l]
    return [r for r in rows if r["output"] == "data/processed/resales.csv"][-1]


@needs_data
def test_raw_file_matches_registered_hash():
    assert clean.sha256_of(clean.RAW_PATH) == "c10cc119d028f884a873eb945db23402f34c2c7bb263f5228834fb5567e6e72d"


@needs_data
def test_row_accounting_matches_raw():
    raw_rows = len(pd.read_csv(clean.RAW_PATH, dtype=str, keep_default_na=False))
    kept = len(pd.read_csv(clean.OUT_DIR / "resales.csv"))
    excluded = len(pd.read_csv(clean.OUT_DIR / "exclusions.csv"))
    last = last_clean_of_frozen_file()
    assert raw_rows == 243176
    assert kept == last["window_rows_kept"] and excluded == last["invalid_rows_in_window"]
    assert raw_rows == kept + excluded + last["outside_window_rows"]


@needs_data
def test_processed_output_quality():
    df = pd.read_csv(clean.OUT_DIR / "resales.csv")
    key = ["month", "town", "flat_type", "storey_mid", "floor_area_sqm", "remaining_lease_months",
           "lease_commence_date", "resale_price", "price_per_sqm"]
    assert df[key].isna().sum().sum() == 0
    assert df["month"].min() == "2023-11-01" and df["month"].max() == "2026-10-01"
    assert df["month"].nunique() == 36
    assert (df["resale_price"] > 0).all() and df["town"].nunique() == 26
    assert df["is_exact_duplicate"].dtype == bool


@needs_data
def test_output_hash_recorded_in_log():
    last = last_clean_of_frozen_file()
    assert last["output_sha256"] == hashlib.sha256((clean.OUT_DIR / "resales.csv").read_bytes()).hexdigest()
