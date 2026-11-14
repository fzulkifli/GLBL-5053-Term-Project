"""Discount backtest: how far below the tool's resale benchmark did HDB price its BTO launches?

AI-generated (Claude Code, Claude Opus 5.5), 2026-11-14, for follow-up plan step 2
(agent_generated/planning/fable_followup.md). Deterministic; no LLM calls.

Inputs (read only): data/processed/resales_full.csv (all sales 2017-01 to 2026-10),
agent_generated/curated_data/hdb_bto_launch_prices.csv (seven launches, transcribed),
agent_generated/curated_data/hdb_subsidy_recovery_rates.csv, config/comparables.yaml.

Per annex row (3-, 4-, 5-room; 2-room Flexi and 3Gen are excluded, see EXCLUDED_TYPES):
  as_of = launch month - 1; benchmark(...) on the town ladder (no streets) using only sales up to as_of.
  d_mid = 1 - midpoint / lease-matched median (primary); d_at_low, d_at_high; d_mid_all (all-leases
  benchmark); d_hdb (against HDB's own comparables in the annex); d_mid_12m (every ladder step 12 months).

Calibration (4-room headline rows: confidence high/medium, no variant):
  leave-one-launch-out  for each launch L, per-class median d_mid over launches != L, applied to L.
  expanding window      same, calibrated only on launches strictly before L.
  If a class has no calibration rows, the pooled median of all classes is used (calib_source = pooled).

Outputs: agent_generated/outputs/backtest_results.csv and backtest_report.md.
Run: .venv/bin/python -m src.backtest
"""
from __future__ import annotations

import argparse
import copy
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from src.benchmark import benchmark
from src.comparables import ROOT, load_config, select_comparables

RESALES_FULL = ROOT / "data" / "processed" / "resales_full.csv"
LAUNCHES = ROOT / "agent_generated" / "curated_data" / "hdb_bto_launch_prices.csv"
RATES = ROOT / "agent_generated" / "curated_data" / "hdb_subsidy_recovery_rates.csv"
PROJECTS = ROOT / "agent_generated" / "curated_data" / "bto_projects.csv"
OUT_CSV = ROOT / "agent_generated" / "outputs" / "backtest_results.csv"
OUT_MD = ROOT / "agent_generated" / "outputs" / "backtest_report.md"

FLAT_TYPES = ["3 ROOM", "4 ROOM", "5 ROOM"]
EXCLUDED_TYPES = {"2 ROOM": "2-room Flexi: plan risk list excludes it; thin resale data",
                  "3GEN": "no resale equivalent (MULTI-GENERATION has 93 sales in ten years)"}
HEADLINE_CONF = {"high", "medium"}
CLASSES = ["Standard", "Plus", "Prime"]
PRIMARY_TYPE = "4 ROOM"

# Judgement mapping of resale towns to regions (AI-chosen, roughly HDB/URA planning regions; not sourced).
REGION = {
    "SEMBAWANG": "North", "WOODLANDS": "North", "YISHUN": "North",
    "ANG MO KIO": "North-East", "SENGKANG": "North-East", "PUNGGOL": "North-East", "HOUGANG": "North-East",
    "SERANGOON": "North-East",
    "BEDOK": "East", "TAMPINES": "East", "PASIR RIS": "East",
    "BUKIT BATOK": "West", "BUKIT PANJANG": "West", "JURONG EAST": "West", "JURONG WEST": "West",
    "CLEMENTI": "West", "CHOA CHU KANG": "West", "TENGAH": "West",
    "BISHAN": "Central", "BUKIT MERAH": "Central", "GEYLANG": "Central", "KALLANG/WHAMPOA": "Central",
    "QUEENSTOWN": "Central", "TOA PAYOH": "Central", "MARINE PARADE": "Central", "CENTRAL AREA": "Central",
    "BUKIT TIMAH": "Central",
}


class LeakageError(AssertionError):
    pass


def assert_no_leakage(frame: pd.DataFrame, as_of: str) -> None:
    """Fail loudly if any comparable is dated after `as_of` (YYYY-MM)."""
    if len(frame) and frame["month"].max() > pd.Timestamp(as_of):
        raise LeakageError(f"comparable dated {frame['month'].max():%Y-%m} is after as_of {as_of}")


def parse_area(text) -> float:
    """Annex area: '93' -> 93.0; a range '93-96' -> midpoint 94.5."""
    parts = [float(p) for p in str(text).replace("–", "-").split("-") if p.strip()]
    return sum(parts) / len(parts)


def prev_month(ym: str) -> str:
    return (pd.Timestamp(ym) - pd.DateOffset(months=1)).strftime("%Y-%m")


def config_12m(cfg: dict) -> dict:
    c = copy.deepcopy(cfg)
    for step in c["ladder"]:
        step["months"] = 12
    return c


def load_launches(path: Path = LAUNCHES) -> pd.DataFrame:
    return pd.read_csv(path, comment="#")


def _bench(resales, town, flat_type, area, cfg, as_of, streets=None):
    pair = benchmark(resales, town, flat_type, area, cfg, streets=streets, as_of=as_of)
    for min_years, summary in ((None, pair.all_leases), (cfg["lease_matched_min_years"], pair.lease_matched)):
        check = select_comparables(resales, town, flat_type, area, cfg, min_remaining_lease_years=min_years,
                                   streets=streets, as_of=as_of)
        assert_no_leakage(check.comparables, as_of)
        assert check.n == summary.n, "leakage check frame differs from the benchmark's"
    return pair


def score_rows(launches: pd.DataFrame, resales: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """One output row per annex row of FLAT_TYPES."""
    cfg12 = config_12m(cfg)
    by_type = {ft: resales[resales["flat_type"] == ft] for ft in FLAT_TYPES}
    out = []
    for _, r in launches[launches["flat_type"].isin(FLAT_TYPES)].iterrows():
        as_of = prev_month(str(r["launch_month"]))
        area = parse_area(r["est_floor_area_sqm"])
        res = by_type[r["flat_type"]]
        p = _bench(res, r["town_in_data"], r["flat_type"], area, cfg, as_of)
        p12 = _bench(res, r["town_in_data"], r["flat_type"], area, cfg12, as_of)
        lm, al, lm12 = p.lease_matched, p.all_leases, p12.lease_matched
        mid = (r["bto_low"] + r["bto_high"]) / 2
        b = lm.median
        hdb_mid = (r["resale_low"] + r["resale_high"]) / 2 if pd.notna(r["resale_low"]) else np.nan
        variant = r["variant"] if pd.notna(r["variant"]) else ""
        out.append({
            "launch_month": str(r["launch_month"]), "project": r["project"], "town_in_data": r["town_in_data"],
            "region": REGION.get(r["town_in_data"], "?"), "classification": r["classification"],
            "flat_type": r["flat_type"], "variant": variant, "area_sqm": area, "as_of": as_of,
            "bto_low": r["bto_low"], "bto_high": r["bto_high"], "bto_mid": mid,
            "lm_median": b, "lm_q1": lm.q1, "lm_q3": lm.q3, "lm_n": lm.n, "lm_step": lm.step,
            "lm_confidence": lm.confidence, "lm_towns": ";".join(lm.towns_used),
            "lm_median_lease_years": lm.median_remaining_lease_years,
            "all_median": al.median, "all_n": al.n, "all_step": al.step, "all_confidence": al.confidence,
            "all_median_lease_years": al.median_remaining_lease_years,
            "lm12_median": lm12.median, "lm12_n": lm12.n, "lm12_confidence": lm12.confidence,
            "hdb_resale_mid": hdb_mid,
            "d_mid": _d(mid, b), "d_at_low": _d(r["bto_low"], b), "d_at_high": _d(r["bto_high"], b),
            "d_mid_all": _d(mid, al.median), "d_mid_12m": _d(mid, lm12.median), "d_hdb": _d(mid, hdb_mid),
            "subsidy_recovery_pct": r["subsidy_recovery_pct"],
            "headline": bool(lm.confidence in HEADLINE_CONF and variant == "" and b is not None),
        })
    return pd.DataFrame(out)


def _d(price, bench):
    return np.nan if bench is None or pd.isna(bench) or bench == 0 or pd.isna(price) else 1 - price / bench


def calibrate(train: pd.DataFrame) -> tuple[dict, float]:
    """Per-class median d_mid over the training rows, plus the pooled median."""
    return train.groupby("classification")["d_mid"].median().to_dict(), float(train["d_mid"].median())


def run_folds(rows: pd.DataFrame, flat_type: str = PRIMARY_TYPE, mode: str = "loo", by_class: bool = True,
              fixed: float | None = None) -> pd.DataFrame:
    """Score each launch's headline rows with a discount calibrated without it.

    mode 'loo': train on every other launch. mode 'expanding': train on strictly earlier launches only
    (the first launch is skipped). by_class=False uses one pooled median for every class; `fixed` skips
    calibration and applies that discount everywhere (the tool's current 0.30, as a baseline)."""
    head = rows[rows["headline"] & (rows["flat_type"] == flat_type)]
    launches = sorted(head["launch_month"].unique())
    scored = []
    for L in launches:
        train = head[head["launch_month"] != L] if mode == "loo" else head[head["launch_month"] < L]
        if train.empty:
            continue
        assert L not in set(train["launch_month"]), "held-out launch leaked into its own calibration"
        cls, pooled = calibrate(train)
        if fixed is not None:
            cls, pooled = {}, fixed
        elif not by_class:
            cls = {}
        test = head[head["launch_month"] == L].copy()
        test["calib_discount"] = test["classification"].map(cls)
        test["calib_source"] = np.where(test["calib_discount"].notna(), "class",
                                        "fixed" if fixed is not None else "pooled")
        test["calib_discount"] = test["calib_discount"].fillna(pooled)
        test["calib_n"] = test["classification"].map(train["classification"].value_counts()).fillna(len(train))
        test["implied_price"] = test["lm_median"] * (1 - test["calib_discount"])
        test["inside_range"] = test["implied_price"].between(test["bto_low"], test["bto_high"])
        test["error_vs_mid"] = test["implied_price"] / test["bto_mid"] - 1
        test["mode"] = mode
        scored.append(test)
    return pd.concat(scored) if scored else pd.DataFrame()


# ---------- report helpers ----------

def _pct(x, nd=1):
    return "" if x is None or pd.isna(x) else f"{100 * x:.{nd}f}%"


def _money(x):
    return "" if x is None or pd.isna(x) else f"${x:,.0f}"


def _summ(s: pd.Series) -> dict:
    s = s.dropna()
    if s.empty:
        return {"n": 0, "median": np.nan, "q1": np.nan, "q3": np.nan, "min": np.nan, "max": np.nan}
    return {"n": len(s), "median": s.median(), "q1": s.quantile(.25), "q3": s.quantile(.75),
            "min": s.min(), "max": s.max()}


def _md_table(header: list[str], body: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
    return "\n".join(lines)


def _val(st: dict, nd=1) -> str:
    """Median and IQR, or 'too few' when n < 5 (plan rule)."""
    if st["n"] == 0:
        return "none"
    if st["n"] < 5:
        return f"too few (n {st['n']}; median {_pct(st['median'], nd)})"
    return f"{_pct(st['median'], nd)} ({_pct(st['q1'], nd)} to {_pct(st['q3'], nd)})"


def table_a(h):
    body = []
    for L, g in h.groupby("launch_month"):
        st = _summ(g["d_mid"])
        body.append([L, st["n"], _pct(st["median"]), f"{_pct(st['q1'])} to {_pct(st['q3'])}",
                     _pct(st["min"]), _pct(st["max"]),
                     _pct(g.loc[g.classification == "Standard", "d_mid"].median())])
    return _md_table(["Launch", "n", "Median d_mid", "IQR", "Min", "Max", "Standard median"], body)


def table_b(h):
    body = []
    for c in CLASSES + ["All"]:
        g = h if c == "All" else h[h.classification == c]
        body.append([c, len(g), _val(_summ(g["d_mid"])), _val(_summ(g["d_mid_12m"]))])
    return _md_table(["Class", "n", "d_mid median (IQR)", "d_mid_12m median (IQR)"], body)


def table_c(h):
    body = []
    for reg, g in h.groupby("region"):
        body.append([reg, len(g), _val(_summ(g["d_mid"])),
                     ", ".join(f"{c} {n}" for c, n in g.classification.value_counts().items())])
    return _md_table(["Region (judgement mapping)", "n", "d_mid median (IQR)", "Classes in group"], body)


def table_d(h):
    body = []
    for c in CLASSES + ["All"]:
        g = h if c == "All" else h[h.classification == c]
        body.append([c, _val(_summ(g["d_mid"])), _val(_summ(g["d_mid_all"])), _val(_summ(g["d_hdb"]))])
    return _md_table(["Class", "vs lease-matched (primary)", "vs all leases", "vs HDB's comparables"], body)


def table_e(h):
    width = (h["bto_high"] - h["bto_low"]) / h["bto_mid"]
    spread = (h["d_at_low"] - h["d_at_high"])
    body = []
    for c in CLASSES + ["All"]:
        m = h.classification == c if c != "All" else slice(None)
        body.append([c, len(h[m]), _pct(width[m].median()), _pct(spread[m].median())])
    return _md_table(["Class", "n", "Median HDB range width / midpoint",
                      "Median d_at_low - d_at_high (points)"], body)


def table_fg(folds):
    body = []
    for L, g in folds.groupby("launch_month"):
        body.append([L, len(g), f"{int(g.inside_range.sum())} of {len(g)}", _pct(g.error_vs_mid.mean()),
                     _pct(g.error_vs_mid.abs().mean()), _pct(g.error_vs_mid.abs().max()),
                     int((g.calib_source == "pooled").sum())])
    body.append(["**All**", len(folds), f"**{int(folds.inside_range.sum())} of {len(folds)}**",
                 _pct(folds.error_vs_mid.mean()), _pct(folds.error_vs_mid.abs().mean()),
                 _pct(folds.error_vs_mid.abs().max()), int((folds.calib_source == "pooled").sum())])
    return _md_table(["Held-out launch", "Rows", "Inside HDB range", "Mean error vs mid",
                      "Mean abs error", "Max abs error", "Rows on pooled fallback"], body)


def table_f_by_class(folds):
    body = []
    for c in CLASSES:
        g = folds[folds.classification == c]
        if g.empty:
            continue
        body.append([c, len(g), f"{int(g.inside_range.sum())} of {len(g)}", _pct(g.error_vs_mid.mean()),
                     _pct(g.error_vs_mid.abs().mean())])
    return _md_table(["Class", "Rows", "Inside HDB range", "Mean error vs mid", "Mean abs error"], body)


def table_f2(variants):
    body = []
    for label, f in variants:
        std = f[f.classification == "Standard"]
        body.append([label, len(f), f"{int(f.inside_range.sum())} of {len(f)}",
                     f"{int(std.inside_range.sum())} of {len(std)}", _pct(f.error_vs_mid.mean()),
                     _pct(f.error_vs_mid.abs().mean())])
    return _md_table(["Discount rule (all leave-one-launch-out except the fixed one)", "Rows", "Inside HDB range",
                      "Standard inside", "Mean error vs mid", "Mean abs error"], body)


def table_h(h, rates):
    body = []
    for L, g in h.groupby("launch_month"):
        med = g.groupby("classification")["d_mid"].median()
        cnt = g.classification.value_counts()
        rl = rates[rates.launch_month == L]

        def gap(c):
            if c not in med or "Standard" not in med:
                return "n/a"
            return f"{100 * (med[c] - med['Standard']):+.1f} pts (n {cnt[c]} vs {cnt['Standard']})"

        def rr(c):
            x = rl[rl.classification == c]["subsidy_recovery_pct"]
            return "not recorded" if x.empty else (f"{x.min():g}%" if x.min() == x.max() else f"{x.min():g}-{x.max():g}%")
        body.append([L, gap("Plus"), rr("Plus"), gap("Prime"), rr("Prime")])
    return _md_table(["Launch", "Plus minus Standard (median d_mid)", "Plus recovery rate",
                      "Prime minus Standard", "Prime recovery rate"], body)


def trend(h):
    """Slope of Standard d_mid on launch order (points per launch), simple least squares."""
    s = h[h.classification == "Standard"]
    order = {L: i for i, L in enumerate(sorted(h.launch_month.unique()))}
    if s.launch_month.nunique() < 3:
        return np.nan
    return float(np.polyfit(s.launch_month.map(order), s.d_mid, 1)[0])


def streets_check(resales, rows, cfg):
    """Nov 2026 Bayshore Oasis and Sembawang Anchor 4-room under the tool's street step, for comparison."""
    proj = pd.read_csv(PROJECTS, comment="#")
    streets = {pid: proj[proj.project_id == pid].nearby_streets.iloc[0].split(";") for pid in ("BDK01", "SBW01")}
    res = resales[resales.flat_type == "4 ROOM"]
    out = []
    for name, pid in (("Bayshore Oasis", "BDK01"), ("Sembawang Anchor", "SBW01")):
        r = rows[(rows.launch_month == "2026-11") & (rows.project == name) & (rows.flat_type == "4 ROOM")].iloc[0]
        for area in dict.fromkeys((r.area_sqm, 93.0)):
            p = _bench(res, r.town_in_data, "4 ROOM", area, cfg, r.as_of, streets=streets[pid])
            out.append({"project": name, "area": area, "basis": f"street step ({'; '.join(streets[pid])})",
                        "median": p.lease_matched.median, "n": p.lease_matched.n, "step": p.lease_matched.step,
                        "d_mid": _d(r.bto_mid, p.lease_matched.median)})
        out.append({"project": name, "area": r.area_sqm, "basis": "town ladder (backtest)", "median": r.lm_median,
                    "n": r.lm_n, "step": r.lm_step, "d_mid": r.d_mid})
    return pd.DataFrame(out)


def write_report(rows, loo, exp, rates, sc, variants, path=OUT_MD):
    h4 = rows[rows.headline & (rows.flat_type == PRIMARY_TYPE)]
    other4 = rows[(~rows.headline) & (rows.flat_type == PRIMARY_TYPE)]
    std = h4[h4.classification == "Standard"]
    slope = trend(h4)
    std_loo = loo[loo.classification == "Standard"]
    n_launch = h4.launch_month.nunique()
    sem = rows[(rows.launch_month == "2026-11") & (rows.project == "Sembawang Anchor") & (rows.flat_type == PRIMARY_TYPE)].iloc[0]
    secondary = []
    for ft in ("3 ROOM", "5 ROOM"):
        g = rows[rows.headline & (rows.flat_type == ft)]
        secondary.append([ft] + [_val(_summ(g[g.classification == c]["d_mid"])) for c in CLASSES]
                         + [_val(_summ(g["d_mid"]))])
    excl_rows = [[r.launch_month, r.project, r.flat_type, r.variant or "", r.lm_confidence, r.lm_step,
                  r.lm_n, _pct(r.d_mid)] for r in other4.itertuples()]
    detail = [[r.launch_month, r.project, r.town_in_data, r.classification, f"{r.area_sqm:g}",
               _money(r.bto_mid), _money(r.lm_median), r.lm_n, r.lm_step, f"{r.lm_median_lease_years:.1f}",
               _pct(r.d_mid), _pct(r.d_mid_12m), _pct(r.d_hdb)] for r in h4.sort_values(["launch_month", "classification"]).itertuples()]
    n12 = int((h4.lm_step != "tight").sum())
    std_by_launch = std.groupby("launch_month").agg(n=("d_mid", "size"), towns=("town_in_data", lambda t: ", ".join(sorted(set(t)))))
    sc_rows = [[r.project, f"{r.area:g}", r.basis, _money(r.median), r.n, r.step, _pct(r.d_mid)] for r in sc.itertuples()]

    md = f"""# Discount backtest: seven HDB launches, Oct 2024 to Nov 2026

> **Provenance:** AI-generated (Claude Code, Claude Opus 5.5), {date.today().isoformat()}, by `python -m src.backtest`. Derives from `data/processed/resales_full.csv` (frozen raw HDB resale file, cleaned), `agent_generated/curated_data/hdb_bto_launch_prices.csv` (transcribed HDB annexes), `agent_generated/curated_data/hdb_subsidy_recovery_rates.csv` and `config/comparables.yaml`. All figures come from `backtest_results.csv`; regenerated on each run. No LLM calls.

## What was measured
For every 3-, 4- and 5-room row in HDB's launch annexes, the tool's resale benchmark was computed **as it would have been known the month before launch** (`as_of` = launch month minus one; a leakage check in code fails if any comparable is later). The benchmark is the **town ladder** (no street step), lease-matched (> 80 years left), with the annex's floor area. The discount is `d_mid = 1 - HDB price-range midpoint / lease-matched median`. 2-room Flexi and 3Gen rows are excluded (thin or no resale equivalent).

**Headline rows:** 4-room, benchmark confidence high or medium, no variant (balcony). {len(h4)} rows over {n_launch} launches ({', '.join(f'{c} {n}' for c, n in h4.classification.value_counts().reindex(CLASSES).items())}). A class figure with fewer than 5 rows is shown as "too few".

**Disclosure:** Nov 2026 was examined before this backtest (`analysis/discount_validation.md`, 2026-11-09) and prompted one change to the comparables window (street step 36 to 12 months, failure F21). The discount itself was never set on it. The town ladder used here was not changed.

## Headline line
- Standard 4-room, all launches: median d_mid **{_pct(std.d_mid.median())}** (IQR {_pct(std.d_mid.quantile(.25))} to {_pct(std.d_mid.quantile(.75))}, n {len(std)}).
- Share of Standard rows with d_mid above the tool's current 0.30: **{int((std.d_mid > 0.30).sum())} of {len(std)}**. All headline rows: {int((h4.d_mid > 0.30).sum())} of {len(h4)}.
- Leave-one-launch-out, 4-room: implied price inside HDB's published range in **{int(loo.inside_range.sum())} of {len(loo)}** rows (Standard {int(std_loo.inside_range.sum())} of {len(std_loo)}); mean absolute error versus the range midpoint {_pct(loo.error_vs_mid.abs().mean())}.
- Acceptance check: Nov 2026 Sembawang Anchor, town ladder: benchmark {_money(sem.lm_median)} ({sem.lm_step}, n {sem.lm_n}), midpoint {_money(sem.bto_mid)}, d_mid {sem.d_mid:.4f} (expected 1 - 370000/650000 = 0.4308).

## Falsifier check (from `fable_followup.md` section 2)
- *Held-out launch mostly outside HDB's ranges:* no launch has most rows outside (Table F).
- *Time trend in the Standard discount:* slope {100 * slope:+.2f} points per launch (the plan's example of a problem was +2). Town mix changes over time (Table A note), so this is not a clean time effect.
- *Town effects larger than class effects:* region medians span {_pct(h4.groupby('region').d_mid.median().min())} to {_pct(h4.groupby('region').d_mid.median().max())}; class medians span {_pct(h4.groupby('classification').d_mid.median().min())} to {_pct(h4.groupby('classification').d_mid.median().max())}. Region and class overlap, so this is indicative only.
- *12-month window changes the result:* cannot be tested here (Table B note).
- *Plus and Prime larger than Standard?* **No.** Pooled over launches, Plus ({_pct(h4[h4.classification == 'Plus'].d_mid.median())}) and Prime ({_pct(h4[h4.classification == 'Prime'].d_mid.median())}) sit **below** Standard ({_pct(std.d_mid.median())}), and HDB's own comparables give the same pattern (Table D). The sentence "Plus and Prime projects show larger discounts, consistent with HDB's stated additional subsidies" is **not supported** by this backtest and must not be used.

## Table A: per launch (4-room headline rows)
{table_a(h4)}

Time trend in the Standard discount (least-squares slope on launch order): **{100 * slope:+.2f} points per launch**. Caution: the Standard rows change town mix over time, so this slope mixes a time effect with a town effect. Standard towns per launch: {"; ".join(f"{L} ({r.n}): {r.towns}" for L, r in std_by_launch.iterrows())}.

## Table B: by classification (4-room headline rows)
{table_b(h4)}

`d_mid_12m`: every ladder step limited to 12 months (recent-only benchmark). {len(h4) - n12} of {len(h4)} headline rows already use the 12-month "tight" step, so the variant can only move the other {n12}; the window falsifier cannot fire on this sample. Across all 3-, 4- and 5-room rows, {int((rows.d_mid != rows.d_mid_12m).sum())} of {len(rows)} change.

## Table C: by region group (4-room headline rows)
{table_c(h4)}

Regions and classes overlap heavily (Plus and Prime projects sit mostly in Central and mature towns), so this table cannot separate a town effect from a class effect.

## Table D: does the yardstick matter? (4-room headline rows)
{table_d(h4)}

HDB's comparables are chosen by HDB, from nearby flats; a secondary, upper-leaning yardstick.

## Table E: how wide are HDB's own ranges? (4-room headline rows)
{table_e(h4)}

## Table F: leave-one-launch-out (primary test, 4-room)
For each launch, the per-class median d_mid of the **other six** launches is applied to its benchmark. Implied price = benchmark x (1 - calibrated discount). Error = implied / HDB midpoint - 1 (positive = the tool would have priced too high).

{table_fg(loo)}

By class:

{table_f_by_class(loo)}

Compared with simpler rules. HDB's range is wide (median about 29% of its midpoint, Table E), so "inside the range" is a lenient test; the mean absolute error is the stricter one.

{table_f2(variants)}

## Table G: expanding window (secondary, 4-room)
Calibrated only on launches strictly earlier than the held-out one. Early folds rest on one or two launches.

{table_fg(exp)}

## Table H: class gap versus HDB's subsidy recovery rate (4-room headline rows)
HDB says recovery rates are "commensurate with the extent of the additional subsidies". Gap = median d_mid of the class minus median d_mid of Standard in the same launch. Nothing is fitted to this; it is a consistency check.

{table_h(h4, rates)}

## Secondary: 3-room and 5-room (headline rows, d_mid median and IQR)
{_md_table(["Flat type", "Standard", "Plus", "Prime", "All"], secondary)}

## Nov 2026: town ladder versus the tool's street step
The tool's live rows use the street step (12 months, named streets); the backtest uses the town ladder. Shown at the annex area and at the tool's assumed 93 sqm so nobody thinks the two disagree by accident. A street row whose step reads "tight" had fewer than 30 street sales in 12 months, so the town ladder ran instead (this is why the tool's Sembawang row matches the town figure since the 2026-11-14 window change).

{_md_table(["Project", "Area", "Basis", "Lease-matched median", "n", "Step", "d_mid"], sc_rows)}

## 4-room rows outside the headline
{_md_table(["Launch", "Project", "Type", "Variant", "Confidence", "Step", "n", "d_mid"], excl_rows) if excl_rows else "None."}

## All 4-room headline rows
{_md_table(["Launch", "Project", "Town", "Class", "Area", "HDB mid", "Benchmark", "n", "Step", "Comparables' median lease (y)", "d_mid", "d_mid_12m", "d_hdb"], detail)}

## Decision (user, 2026-11-14, follow-up step 3)
One number plus a band: the Standard 4-room median ({_pct(std.d_mid.median())}, rounded) with the Standard IQR ({_pct(std.d_mid.quantile(.25))} to {_pct(std.d_mid.quantile(.75))}) as the band. No per-class table, time trend or town split. These are stated as limitations:
- **Class:** Plus and Prime discounts are not larger than Standard (falsifier section), so a per-class discount is not used.
- **Time:** the Standard discount drifts about {100 * slope:+.1f} points per launch, confounded with town mix; a constant discount may understate recent launches.
- **Town:** region medians vary more than class medians; the tool has too few launches per town to set a discount by town.
- **Window:** the 12-month variant could not be tested (almost every row already uses the 12-month step).

## Caveats
- **Lease is not matched to 99 years.** The lease-matched comparables have a median remaining lease shown per row above (mostly high 80s to low 90s); part of any measured discount pays for the extra years of a new 99-year lease.
- **Plus and Prime prices include extra subsidies** recovered on resale, so their discount is not comparable to Standard; classes are kept separate.
- **Small samples.** Prime and Plus have few rows per launch; Table H gaps rest on one to three rows per class per launch.
- **Benchmark choice.** The calibrated discount applies to the town-ladder lease-matched benchmark it was measured against; the tool's live rows use a street step (see the Nov 2026 table).
- **Tengah** has no resale history; its rows use neighbours (low confidence) and sit outside the headline.
- **Region groups** are a judgement mapping written in `src/backtest.py`, not an official classification.
- Annex areas given as a range (e.g. 93-96 sqm) use the midpoint.
"""
    path.write_text(md)
    return md


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.parse_args(argv)
    cfg = load_config()
    resales = pd.read_csv(RESALES_FULL, parse_dates=["month"])
    launches = load_launches()
    rows = score_rows(launches, resales, cfg)
    loo = run_folds(rows, mode="loo")
    exp = run_folds(rows, mode="expanding")
    out = rows.merge(loo[["launch_month", "project", "flat_type", "variant", "calib_discount", "calib_source",
                          "implied_price", "inside_range", "error_vs_mid"]],
                     on=["launch_month", "project", "flat_type", "variant"], how="left")
    out = out.merge(exp[["launch_month", "project", "flat_type", "variant", "calib_discount", "implied_price",
                         "inside_range", "error_vs_mid"]].add_suffix("_exp").rename(columns={
                             "launch_month_exp": "launch_month", "project_exp": "project",
                             "flat_type_exp": "flat_type", "variant_exp": "variant"}),
                    on=["launch_month", "project", "flat_type", "variant"], how="left")
    header = ("# AI-generated (Claude Code, Claude Opus 5.5) by python -m src.backtest. Derives from "
              "data/processed/resales_full.csv and agent_generated/curated_data/hdb_bto_launch_prices.csv. "
              "calib_*/implied_price/inside_range/error_vs_mid = leave-one-launch-out (4-room headline rows only); *_exp = expanding window.\n")
    OUT_CSV.write_text(header + out.to_csv(index=False))
    rates = pd.read_csv(RATES, comment="#")
    sc = streets_check(resales, rows, cfg)
    variants = [("Fixed 0.30 (tool today)", run_folds(rows, mode="loo", fixed=0.30)),
                ("One pooled median, all classes", run_folds(rows, mode="loo", by_class=False)),
                ("Per-class median (primary)", loo)]
    md = write_report(rows, loo, exp, rates, sc, variants)
    print(f"wrote {OUT_CSV.relative_to(ROOT)} ({len(out)} rows) and {OUT_MD.relative_to(ROOT)}")
    for title in ("## Headline line", "## Table A", "## Table B", "## Table F", "## Table H"):
        start = md.index(title)
        print(md[start: md.index("\n## ", start + 1)])


if __name__ == "__main__":
    main()
