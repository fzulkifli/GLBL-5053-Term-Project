"""Finalise the parsed annex rows: footnote flags, source page, subsidy recovery rate; write the curated CSV
and a transcription-check markdown with 3 random rows per launch beside the raw text line.
Usage: finalize.py <text_dir> <draft_csv> <rates_csv> <out_csv> <check_md>
"""
import csv, random, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from parse_annex import LAUNCHES, supply_section

text_dir, draft, rates_csv, out_csv, check_md = sys.argv[1:6]
rows = list(csv.DictReader(open(draft)))
rates = {(r["launch_month"], r["project"]): r for r in csv.DictReader(l for l in open(rates_csv) if not l.startswith("#"))}

texts, flags = {}, {}
for launch, (stem, src, projects) in LAUNCHES.items():
    t = (Path(text_dir) / f"{stem}.txt").read_text()
    texts[launch] = t
    sec = " ".join(supply_section(t).split())
    for name, tok, *_ in projects:
        i = sec.find(tok)
        head = sec[i: i + len(tok) + 25]
        head = head.split(" 2-room")[0].split(" 3-room")[0].split(" 4-room")[0].split(" CCA")[0]
        flags[(launch, name)] = ("~" in head, "^^" in head)

def page_of(text, low, high):
    pat = re.compile(r"\$" + f"{int(low):,}" + r"\s*-\s*\$" + f"{int(high):,}")
    for i, page in enumerate(text.split("===== PAGE ")[1:], 1):
        if pat.search(page):
            return i, next(l.strip() for l in page.splitlines() if pat.search(l))
    return "", ""

out = []
for r in rows:
    fin, white = flags[(r["launch_month"], r["project"])]
    page, line = page_of(texts[r["launch_month"]], r["bto_low"], r["bto_high"])
    rate = rates.get((r["launch_month"], r["project"]))
    notes = []
    if fin: notes.append("price includes floor finishes, internal doors and sanitary fittings (annex '~'); HDB also gives a lower price without them")
    if white: notes.append("white-flat layout offered at a lower price (annex '^^'); published range is the standard layout")
    if r["flat_type"] == "2 ROOM": notes.append(f"2-room Flexi {'Type 1' if r['variant']=='flexi_type1' else 'Type 2'}, 99-year lease price; HDB's resale comparables cover both types together")
    if r["flat_type"] == "3GEN": notes.append("3Gen: no usable resale benchmark (resale MULTI-GENERATION flats average about 164 sqm and are rare); exclude from headline")
    if r["variant"] == "balcony": notes.append("4-room with balcony; not in HDB's comparables table; exclude from headline")
    if r["classification"] in ("Plus", "Prime") and not rate: notes.append("subsidy recovery rate not recorded (launch page not saved)")
    if rate and rate["classification"] != r["classification"]: notes.append(f"CLASS MISMATCH with rates file ({rate['classification']})")
    w = r["est_waiting_months_raw"]
    nums = [int(x) for x in re.findall(r"\d{2}", w)]
    out.append({**r, "est_waiting_months": round(sum(nums) / len(nums), 1) if nums else "",
                "includes_finishes": "yes" if fin else "no", "white_flat_option": "yes" if white else "no",
                "subsidy_recovery_pct": rate["subsidy_recovery_pct"] if rate else "",
                "source_page": page, "note": "; ".join(notes), "_line": line})

cols = ["launch_month", "project", "town_in_data", "town_basis", "classification", "flat_type", "variant", "units",
        "est_waiting_months_raw", "est_waiting_months", "est_floor_area_sqm", "internal_floor_area_sqm", "bto_low", "bto_high",
        "resale_low", "resale_high", "resale_area_sqm_text", "resale_remaining_lease_years", "subsidy_recovery_pct",
        "includes_finishes", "white_flat_option", "crosscheck", "source_file", "source_page", "note"]
header = """# AI-generated transcription (Claude Code, Claude Opus 5.5), 2026-11-14, for the discount backtest (fable_followup.md step 1).
# Derives from: raw_materials/hdb_bto_annexes/*.pdf and raw_materials/hdb_nov2026_bto_annex_a.pdf (HDB BTO launch annexes; Oct 2024 prices are in Annex B),
#   read with pypdf and parsed by a script (no figures typed by hand); subsidy_recovery_pct joined from agent_generated/curated_data/hdb_subsidy_recovery_rates.csv.
# Rows: every 2-room Flexi (99-year), 3-room, 4-room, 5-room and 3Gen row in each annex's supply table. Excluded: Community Care Apartments (30/40-year leases for seniors) and the short-lease 2-room Flexi tables (buyers aged 55+).
# Not transcribed on purpose: HDB's 'price including grants' (the published price minus an illustrative EHG; the tool computes grants itself) and the prices without floor finishes (flagged in includes_finishes). bto_* = indicative price range excluding grants, 99-year lease.
# Each row's price range was found again in HDB's per-project comparables table (crosscheck = matched; 2-room Flexi is matched on the project's combined Type 1 and Type 2 range); resale_* = HDB's chosen nearby resale transactions from that table.
# town_in_data: town name as in the resale data; town_basis says where it comes from (launch-page tables for Oct 2024 to Jun 2026; inferred for Nov 2026, reason given).
# est_floor_area_sqm includes the air-conditioner ledge (annex '*'); a range such as 93-96 means several layouts.
# resale_remaining_lease_years: the first figure in each comparables table's note (it may cover several flat types).
"""
with open(out_csv, "w", newline="") as f:
    f.write(header)
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    w.writeheader(); w.writerows(out)

random.seed(20261114)
md = ["# Transcription check: HDB launch annexes", "",
      "> AI-generated (Claude Code, Claude Opus 5.5), 2026-11-14. Derives from `agent_generated/curated_data/hdb_bto_launch_prices.csv` and the raw annex PDFs. Three rows per launch, chosen at random (seed 20261114), shown beside the line of PDF text they were parsed from. For the user's spot-check (fable_followup.md step 1).", "",
      f"Rows: {len(out)} (4-room: {sum(r['flat_type']=='4 ROOM' for r in out)}). Price ranges cross-checked against HDB's comparables tables: {sum(r['crosscheck']=='matched' for r in out)} of {len(out)} (3Gen rows and the Toa Payoh Hillside balcony variant are not in HDB's comparables tables).", ""]
for launch in LAUNCHES:
    lr = [r for r in out if r["launch_month"] == launch]
    md += [f"## {launch} ({LAUNCHES[launch][1]})", "", "| Project | Flat | Class | Units | Area | Range | PDF page | Raw text line |", "|---|---|---|---|---|---|---|---|"]
    for r in random.sample(lr, min(3, len(lr))):
        md.append(f"| {r['project']} | {r['flat_type']} | {r['classification']} | {r['units']} | {r['est_floor_area_sqm']} | ${int(r['bto_low']):,} to ${int(r['bto_high']):,} | {r['source_page']} | `{r['_line']}` |")
    md.append("")
Path(check_md).write_text("\n".join(md) + "\n")
print(len(out), "rows written;", sum(1 for r in out if not r["source_page"]), "without page;", sum("MISMATCH" in r["note"] for r in out), "class mismatches")
print("Plus/Prime rows without a rate:", sorted({(r['launch_month'], r['project']) for r in out if r['classification'] in ('Plus','Prime') and not r['subsidy_recovery_pct']}))
