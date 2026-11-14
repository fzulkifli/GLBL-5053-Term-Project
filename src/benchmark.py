"""Stage 3: resale-equivalent benchmark from comparables.

Not a "true value" of a flat. For one project (town, flat type, floor area) it reports
two summaries of what similar resale flats sold for in the frozen data:

  all_leases     headline; every remaining lease. Labelled "lease-unadjusted".
  lease_matched  only sales with more than `lease_matched_min_years` of lease left,
                 closer to a new ~99-year BTO lease.

Each summary is median, interquartile range (pandas linear interpolation), n, the
ladder step used and a confidence flag. The gap between the two is reported, not hidden.

Limitation: the benchmark does not control for flat model; older towns may mix very
different flat types. The same note travels with every result in `BenchmarkPair.note`.
"""
from dataclasses import dataclass

import pandas as pd

from src.comparables import ComparablesResult, load_config, select_comparables

LEASE_UNADJUSTED_LABEL = "resale-equivalent, lease-unadjusted"
FLAT_MODEL_NOTE = "Benchmark does not control for flat model; older towns may mix very different flat types."


@dataclass
class Benchmark:
    label: str
    median: float | None
    q1: float | None
    q3: float | None
    n: int
    step: str | None
    confidence: str
    towns_used: list[str]
    steps_tried: list[tuple[str, int]]
    min_remaining_lease_years: float | None
    median_remaining_lease_years: float | None = None   # of the comparables used


@dataclass
class BenchmarkPair:
    town: str
    flat_type: str
    area_sqm: float | None
    as_of: str
    all_leases: Benchmark
    lease_matched: Benchmark
    gap_abs: float | None   # lease_matched.median - all_leases.median
    gap_pct: float | None   # gap_abs / all_leases.median
    note: str = FLAT_MODEL_NOTE


def summarise(result: ComparablesResult, label: str, min_years: float | None) -> Benchmark:
    prices = result.comparables["resale_price"]
    empty = prices.empty
    return Benchmark(
        label=label,
        median=None if empty else float(prices.median()),
        q1=None if empty else float(prices.quantile(0.25)),
        q3=None if empty else float(prices.quantile(0.75)),
        n=result.n, step=result.step, confidence=result.confidence,
        towns_used=result.towns_used, steps_tried=result.steps_tried,
        min_remaining_lease_years=min_years,
        median_remaining_lease_years=None if empty else float(result.comparables["remaining_lease_months"].median()) / 12,
    )


def benchmark(
    resales: pd.DataFrame,
    town: str,
    flat_type: str,
    area_sqm: float | None = None,
    config: dict | None = None,
    streets: list[str] | None = None,
    as_of: str | None = None,
) -> BenchmarkPair:
    """`as_of` (YYYY-MM): use only sales up to that month (see `select_comparables`)."""
    cfg = config or load_config()
    min_years = cfg["lease_matched_min_years"]
    everything = select_comparables(resales, town, flat_type, area_sqm, cfg, streets=streets, as_of=as_of)
    matched = select_comparables(resales, town, flat_type, area_sqm, cfg, min_remaining_lease_years=min_years,
                                 streets=streets, as_of=as_of)
    a = summarise(everything, LEASE_UNADJUSTED_LABEL, None)
    m = summarise(matched, f"resale-equivalent, remaining lease > {min_years:g} years", min_years)
    gap = None if a.median is None or m.median is None else m.median - a.median
    return BenchmarkPair(
        town=town.strip().upper(), flat_type=flat_type.strip().upper(), area_sqm=area_sqm,
        as_of=everything.as_of, all_leases=a, lease_matched=m,
        gap_abs=gap, gap_pct=None if gap is None else gap / a.median,
    )
