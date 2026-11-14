"""Stage 2: select comparable resale transactions for a project's flat type.

Walks a widening ladder (config/comparables.yaml) and stops at the first step
with enough comparables. Deterministic: the recency window is anchored to the
latest month in the data, not to today's date. No price is computed here.
"""
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "comparables.yaml"
RESALES_PATH = ROOT / "data" / "processed" / "resales.csv"


@dataclass
class ComparablesResult:
    comparables: pd.DataFrame
    n: int
    step: str | None             # name of the ladder step used (the widest one if insufficient)
    confidence: str              # high / medium / low / insufficient
    towns_used: list[str]
    steps_tried: list[tuple[str, int]] = field(default_factory=list)  # (step name, n found)
    as_of: str = ""              # latest month in the data, YYYY-MM


def load_config(path: Path = CONFIG_PATH) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def load_resales(path: Path = RESALES_PATH) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["month"])


def select_comparables(
    resales: pd.DataFrame,
    town: str,
    flat_type: str,
    area_sqm: float | None = None,
    config: dict | None = None,
    min_remaining_lease_years: float | None = None,
    streets: list[str] | None = None,
    as_of: str | None = None,
) -> ComparablesResult:
    """Return comparables for `flat_type` in `town` (and, if needed, its neighbours).

    `area_sqm` is the project flat's floor area; when None, area filters are skipped.
    `min_remaining_lease_years`, when set, keeps only sales with strictly more than that
    many years of lease left, at every ladder step. The recency window is still anchored
    to the latest month of the unfiltered data.
    `streets`, when given, are tried first (config `street_step`, same town only); if that step
    has fewer than `min_comparables` rows the normal town ladder runs as before.
    `as_of` (YYYY-MM), when set, drops every sale after that month and anchors the recency window
    to it, so a benchmark can be computed as it would have been known at that date (backtesting).
    """
    cfg = config or load_config()
    town, flat_type = town.strip().upper(), flat_type.strip().upper()
    latest = resales["month"].max() if as_of is None else pd.Timestamp(as_of)
    base = resales[resales["flat_type"] == flat_type]
    if as_of is not None:
        base = base[base["month"] <= latest]
    if min_remaining_lease_years is not None:
        base = base[base["remaining_lease_months"] > min_remaining_lease_years * 12]

    steps_tried: list[tuple[str, int]] = []
    result = None
    steps = cfg["ladder"]
    if streets and cfg.get("street_step"):
        steps = [{**cfg["street_step"], "towns": "same", "streets": [x.strip().upper() for x in streets]}] + steps
    for step in steps:
        towns = [town] + (cfg["neighbours"].get(town, []) if step["towns"] == "neighbours" else [])
        cutoff = latest - pd.DateOffset(months=step["months"] - 1)
        mask = base["town"].isin(towns) & (base["month"] >= cutoff)
        if "streets" in step:
            mask &= base["street_name"].isin(step["streets"])
        tol = step["area_tolerance"]
        if tol is not None and area_sqm is not None:
            mask &= (base["floor_area_sqm"] - area_sqm).abs() <= tol * area_sqm
        found = base[mask]
        steps_tried.append((step["name"], len(found)))
        result = (step, towns, found)
        if len(found) >= cfg["min_comparables"]:
            return ComparablesResult(found.copy(), len(found), step["name"], step["confidence"],
                                     towns, steps_tried, latest.strftime("%Y-%m"))

    step, towns, found = result
    return ComparablesResult(found.copy(), len(found), step["name"], "insufficient",
                             towns, steps_tried, latest.strftime("%Y-%m"))
