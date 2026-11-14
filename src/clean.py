"""Stage 1b: clean the frozen HDB resale CSV into data/processed/.

Reads the raw file (never modifies it), keeps the most recent 36 months, parses
and standardises fields, flags exact duplicates, and logs every excluded row.

Outputs:
  data/processed/resales.csv       cleaned rows
  data/processed/exclusions.csv    rows that failed validation, with a reason
  agent_generated/outputs/cleaning_report.md
  logs/provenance.jsonl            one appended line with row counts and SHA-256

Usage: .venv/bin/python -m src.clean
       .venv/bin/python -m src.clean --window-months 120 --tag full
  (backtest history; writes resales_full.csv, exclusions_full.csv, cleaning_report_full.md and never
   touches the default 36-month outputs)
"""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "raw_materials" / "ResaleflatpricesbasedonregistrationdatefromJan2017onwards.csv"
OUT_DIR = ROOT / "data" / "processed"
REPORT_PATH = ROOT / "agent_generated" / "outputs" / "cleaning_report.md"
LOG_PATH = ROOT / "logs" / "provenance.jsonl"

WINDOW_MONTHS = 36  # decided by the user 2026-10-20: last 3 years, ending at the latest month in the file
RAW_COLUMNS = [
    "month", "town", "flat_type", "block", "street_name", "storey_range",
    "floor_area_sqm", "flat_model", "lease_commence_date", "remaining_lease", "resale_price",
]
TEXT_COLUMNS = ["town", "flat_type", "block", "street_name", "storey_range", "flat_model"]
AREA_RANGE_SQM = (20, 400)
MAX_LEASE_MONTHS = 99 * 12

LEASE_RE = re.compile(r"^\s*(\d+)\s+years?(?:\s+(\d+)\s+months?)?\s*$", re.IGNORECASE)
STOREY_RE = re.compile(r"^\s*(\d+)\s+TO\s+(\d+)\s*$", re.IGNORECASE)


def parse_remaining_lease(text: str) -> float:
    """'50 years 05 months' -> 605; '80 years' -> 960; '1 year 1 month' -> 13. NaN if unparseable."""
    m = LEASE_RE.match(text or "")
    if not m:
        return float("nan")
    return int(m.group(1)) * 12 + int(m.group(2) or 0)


def parse_storey_range(text: str) -> tuple[float, float]:
    """'07 TO 09' -> (7, 9). (NaN, NaN) if unparseable."""
    m = STOREY_RE.match(text or "")
    if not m:
        return float("nan"), float("nan")
    return float(m.group(1)), float(m.group(2))


def clean_frame(raw: pd.DataFrame, window_months: int = WINDOW_MONTHS) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Return (cleaned, exclusions, stats). `raw` must hold the 11 raw columns as strings."""
    df = raw[RAW_COLUMNS].copy()
    stats = {"raw_rows": len(df)}

    for col in TEXT_COLUMNS:
        df[col] = df[col].str.strip().str.replace(r"\s+", " ", regex=True)

    df["month"] = pd.to_datetime(df["month"].str.strip(), format="%Y-%m", errors="coerce")
    df["floor_area_sqm"] = pd.to_numeric(df["floor_area_sqm"], errors="coerce")
    df["lease_commence_date"] = pd.to_numeric(df["lease_commence_date"], errors="coerce")
    df["resale_price"] = pd.to_numeric(df["resale_price"], errors="coerce")
    df["remaining_lease_months"] = df["remaining_lease"].map(parse_remaining_lease)
    storeys = df["storey_range"].map(parse_storey_range)
    df["storey_low"] = storeys.map(lambda s: s[0])
    df["storey_high"] = storeys.map(lambda s: s[1])
    df["storey_mid"] = (df["storey_low"] + df["storey_high"]) / 2

    # Rows with an unparseable month cannot be placed in the window; they are excluded below.
    latest = df["month"].max()
    window_start = latest - pd.DateOffset(months=window_months - 1)
    stats.update(latest_month=latest.strftime("%Y-%m"), window_start=window_start.strftime("%Y-%m"))
    in_window = df["month"] >= window_start
    stats["outside_window_rows"] = int((~in_window & df["month"].notna()).sum())
    stats["outside_window_by_year"] = (
        df[~in_window & df["month"].notna()].groupby(df["month"].dt.year).size().to_dict()
    )

    df["flat_age_at_sale"] = df["month"].dt.year - df["lease_commence_date"]
    df["price_per_sqm"] = df["resale_price"] / df["floor_area_sqm"]

    checks = {
        "month unparseable": df["month"].isna(),
        "resale_price missing or not positive": ~(df["resale_price"] > 0),
        f"floor_area_sqm missing or outside {AREA_RANGE_SQM}": ~df["floor_area_sqm"].between(*AREA_RANGE_SQM),
        "lease_commence_date missing or after sale year": ~(df["flat_age_at_sale"] >= 0),
        f"remaining_lease unparseable or outside 0-{MAX_LEASE_MONTHS} months":
            ~df["remaining_lease_months"].between(0, MAX_LEASE_MONTHS),
        "storey_range unparseable": df["storey_low"].isna(),
        "empty text field": (df[TEXT_COLUMNS] == "").any(axis=1),
    }
    reason = pd.Series("", index=df.index)
    for label, bad in checks.items():
        sep = reason.map(lambda r: "; " if r else "")
        reason = reason + (sep + label).where(bad, "")
    invalid = (reason != "") & (in_window | df["month"].isna())

    exclusions = raw.loc[invalid, RAW_COLUMNS].assign(reason=reason[invalid])
    stats["invalid_rows_in_window"] = int(invalid.sum())

    out = df[in_window & ~invalid].copy()
    out["is_exact_duplicate"] = out.duplicated(subset=RAW_COLUMNS, keep=False)
    stats["window_rows_kept"] = len(out)
    stats["duplicate_rows_flagged"] = int(out["is_exact_duplicate"].sum())
    stats["duplicate_extra_copies"] = int(out.duplicated(subset=RAW_COLUMNS, keep="first").sum())

    # Only the midpoint is kept (user decision 2026-10-21); storey_range still holds the original band.
    out = out.drop(columns=["storey_low", "storey_high"])
    out["month"] = out["month"].dt.strftime("%Y-%m-%d")
    out = out.sort_values(["month", "town", "street_name", "block"], kind="stable").reset_index(drop=True)
    return out, exclusions, stats


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_report(stats: dict, raw_sha: str, out_sha: str, cleaned: pd.DataFrame,
                 window_months: int = WINDOW_MONTHS, out_name: str = "resales.csv",
                 exclusions_name: str = "exclusions.csv", report_path: Path = REPORT_PATH) -> None:
    by_year = ", ".join(f"{y}: {n:,}" for y, n in sorted(stats["outside_window_by_year"].items()))
    models = ", ".join(sorted(cleaned["flat_model"].unique()))
    text = f"""# Cleaning report: HDB resale data

> **Provenance:** AI-generated by `src/clean.py` on {datetime.now(timezone.utc).date()}. Derived from `raw_materials/{RAW_PATH.name}` (SHA-256 `{raw_sha}`). The raw file was not modified. Regenerated each time the script runs.

## Row accounting
| Step | Rows |
|------|------|
| Raw file | {stats['raw_rows']:,} |
| Outside the {window_months}-month window (before {stats['window_start']}) | {stats['outside_window_rows']:,} |
| In window but failed validation (see `data/processed/{exclusions_name}`) | {stats['invalid_rows_in_window']:,} |
| **Kept in `data/processed/{out_name}`** | **{stats['window_rows_kept']:,}** |

Check: {stats['raw_rows']:,} = {stats['outside_window_rows']:,} + {stats['invalid_rows_in_window']:,} + {stats['window_rows_kept']:,}.

Rows outside the window, by year: {by_year}. They are excluded by a user decision (2026-10-20), not by a data problem, so they are counted here and not listed row by row.

## Assumptions
- Window = the {window_months} months ending at the latest month in the file ({stats['latest_month']}), so {stats['window_start']} to {stats['latest_month']}.
- Exact duplicates are **flagged, not removed** (`is_exact_duplicate` is true for every copy). The data has no transaction ID, so identical rows may be genuine separate sales. In the kept data: {stats['duplicate_rows_flagged']:,} flagged rows, {stats['duplicate_extra_copies']:,} of them extra copies.
- Text is trimmed and whitespace-collapsed; casing and labels are kept as in the source. `flat_model` values are not merged.
- Validation limits: price > 0; floor area {AREA_RANGE_SQM[0]}-{AREA_RANGE_SQM[1]} sqm; lease start year not after sale year; remaining lease 0-{MAX_LEASE_MONTHS} months; storey range parseable.
- Derived columns: `remaining_lease_months`, `storey_mid` (midpoint of the `storey_range` band, e.g. "07 TO 09" gives 8), `flat_age_at_sale` (sale year minus lease start year), `price_per_sqm`.

## Distinct `flat_model` values kept
{models}

## Output
`data/processed/{out_name}` SHA-256 `{out_sha}`
"""
    report_path.write_text(text)


def main(argv: list[str] | None = None) -> None:
    import argparse
    ap = argparse.ArgumentParser(description="Clean the frozen HDB resale CSV.")
    ap.add_argument("--window-months", type=int, default=WINDOW_MONTHS, help=f"months kept (default {WINDOW_MONTHS})")
    ap.add_argument("--tag", default="", help="suffix for output names, e.g. 'full' -> resales_full.csv")
    args = ap.parse_args(argv)
    if args.window_months != WINDOW_MONTHS and not args.tag:
        ap.error("a non-default --window-months needs --tag, so the frozen 36-month outputs are never overwritten")
    sfx = f"_{args.tag}" if args.tag else ""
    out_name, exclusions_name = f"resales{sfx}.csv", f"exclusions{sfx}.csv"
    report_path = REPORT_PATH.with_name(f"cleaning_report{sfx}.md")

    raw = pd.read_csv(RAW_PATH, dtype=str, keep_default_na=False)
    cleaned, exclusions, stats = clean_frame(raw, args.window_months)
    assert stats["raw_rows"] == stats["outside_window_rows"] + stats["invalid_rows_in_window"] + stats["window_rows_kept"], \
        "row accounting does not add up"

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / out_name
    cleaned.to_csv(out_path, index=False)
    exclusions.to_csv(OUT_DIR / exclusions_name, index=False)

    raw_sha, out_sha = sha256_of(RAW_PATH), sha256_of(out_path)
    write_report(stats, raw_sha, out_sha, cleaned, args.window_months, out_name, exclusions_name, report_path)
    record = {
        "event": "cleaned", "script": "src/clean.py", "input": f"raw_materials/{RAW_PATH.name}", "input_sha256": raw_sha,
        "output": f"data/processed/{out_name}", "output_sha256": out_sha, "window_months": args.window_months,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **{k: v for k, v in stats.items() if k != "outside_window_by_year"},
    }
    with open(LOG_PATH, "a") as f:
        f.write(json.dumps(record) + "\n")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
