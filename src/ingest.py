"""Stage 1a: download the HDB resale dataset once and freeze it in raw_materials/.

The raw file is written once, never overwritten, and made read-only. Its source,
date, row count and SHA-256 are appended to logs/provenance.jsonl.

Usage: .venv/bin/python -m src.ingest
"""
import csv
import hashlib
import json
import os
import time
from datetime import date, datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "raw_materials"
LOG_PATH = ROOT / "logs" / "provenance.jsonl"

RESOURCE_ID = "d_8b84c4ee58e3cfc0ece0d773c8ca6abc"
API_URL = "https://data.gov.sg/api/action/datastore_search"
DATASET_TITLE = "Resale flat prices based on registration date from Jan-2017 onwards"
MAX_RETRIES = 6
MIN_ROWS = 200_000  # Jan 2017 onwards was 243,060 rows on 2026-10-20


BULK_URL = f"https://api-open.data.gov.sg/v1/public/api/datasets/{RESOURCE_ID}"


def api_total() -> int:
    """Row count according to the live datastore API, used as an integrity check."""
    params = {"resource_id": RESOURCE_ID, "limit": 1}
    resp = requests.get(API_URL, params=params, timeout=60)
    resp.raise_for_status()
    return resp.json()["result"]["total"]


def bulk_download_url() -> str:
    """Ask data.gov.sg to prepare the full CSV and return its temporary download URL.

    The row-paging API stops returning rows after offset 85,000, so it cannot be
    used to fetch the whole dataset.
    """
    for attempt in range(MAX_RETRIES):
        resp = requests.get(f"{BULK_URL}/initiate-download", timeout=60)
        if resp.json().get("code") != 24:  # 24 = rate limited
            break
        time.sleep(10)
    for _ in range(60):
        body = requests.get(f"{BULK_URL}/poll-download", timeout=60).json()
        data = body.get("data") or {}
        if data.get("status") == "DOWNLOAD_SUCCESS":
            return data["url"]
        time.sleep(5)
    raise RuntimeError("bulk download was not ready after polling")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(out_path: Path) -> dict:
    if out_path.exists():
        raise FileExistsError(f"{out_path} already exists; raw data is never overwritten")

    expected = api_total()
    url = bulk_download_url()
    tmp_path = out_path.with_suffix(".csv.part")
    with requests.get(url, stream=True, timeout=120) as resp:
        resp.raise_for_status()
        with tmp_path.open("wb") as f:
            for chunk in resp.iter_content(chunk_size=1 << 20):
                f.write(chunk)

    with tmp_path.open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        columns = next(reader)
        rows = sum(1 for _ in reader)

    if rows != expected:
        tmp_path.unlink()
        raise RuntimeError(f"integrity check failed: file has {rows} rows, API total is {expected}")

    # The source can be mid-refresh and report a consistent but partial total, so a
    # row-count match alone is not enough: require plausible size and recency too.
    months = sorted({row[columns.index("month")] for row in csv.reader(tmp_path.open(newline="", encoding="utf-8")) if row[0] != "month"})
    latest = months[-1]
    cutoff = date.today().replace(day=1)
    cutoff = date(cutoff.year - (cutoff.month <= 2), (cutoff.month - 3) % 12 + 1, 1).strftime("%Y-%m")
    if rows < MIN_ROWS or latest < cutoff:
        tmp_path.unlink()
        raise RuntimeError(
            f"dataset looks partial: {rows} rows, latest month {latest} (need >= {MIN_ROWS} rows and month >= {cutoff}); "
            "data.gov.sg may be mid-refresh, retry later"
        )

    os.replace(tmp_path, out_path)
    out_path.chmod(0o444)
    return {"rows": rows, "columns": columns, "download_url": url.split("?")[0], "latest_month": latest, "api_total": expected}


def log_provenance(entry: dict) -> None:
    LOG_PATH.parent.mkdir(exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def main() -> None:
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%MZ")
    out_path = RAW_DIR / f"resale_flat_prices_2017_onwards_{stamp}.csv"
    print(f"Downloading {DATASET_TITLE} -> {out_path.name}")
    info = download(out_path)
    entry = {
        "event": "raw_download",
        "file": str(out_path.relative_to(ROOT)),
        "source": f"{BULK_URL}/initiate-download",
        "bulk_file_url": info["download_url"],
        "api_total_at_download": info["api_total"],
        "latest_month": info["latest_month"],
        "dataset": DATASET_TITLE,
        "licence": "Singapore Open Data Licence",
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rows": info["rows"],
        "columns": info["columns"],
        "sha256": sha256_of(out_path),
    }
    log_provenance(entry)
    print(json.dumps(entry, indent=2))


if __name__ == "__main__":
    main()
