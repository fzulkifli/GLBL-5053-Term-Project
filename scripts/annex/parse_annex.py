"""Parse HDB BTO annex text dumps (from dump.py) into one row per project and 3/4/5-room flat type.

Two independent sources inside each annex are parsed and cross-checked:
  supply table  Table X(1)(a): units, floor areas, indicative price range, under Standard/Plus/Prime headers
  comparables   Table X(1)(b..): per project, price range again, area, HDB's nearby resale range and remaining lease
Usage: parse_annex.py <text_dir> <out_csv>
"""
import csv, re, sys
from pathlib import Path

LAUNCHES = {  # launch -> (text file, source pdf, [(project, distinctive token in supply table, town_in_data, town_basis)])
    "2024-10": ("2024-10_annex_b", "hdb_bto_annexes/2024-10_annex_b.pdf", [
        ("West BrickVille @ Bukit Batok", "West BrickVille", "BUKIT BATOK", "launch page Table 1"),
        ("Taman Jurong Skyline", "Taman Jurong", "JURONG WEST", "launch page Table 1"),
        ("Costa Riviera I & II", "Costa Riviera", "PASIR RIS", "launch page Table 1"),
        ("Fernvale Oasis", "Fernvale Oasis", "SENGKANG", "launch page Table 1"),
        ("Fernvale Sails", "Fernvale Sails", "SENGKANG", "launch page Table 1"),
        ("Marsiling Ridge", "Marsiling Ridge", "WOODLANDS", "launch page Table 1"),
        ("Central Trio @ AMK", "Central Trio", "ANG MO KIO", "launch page Table 1"),
        ("Bayshore Vista", "Bayshore Vista", "BEDOK", "launch page Table 1"),
        ("Bayshore Palms", "Bayshore Palms", "BEDOK", "launch page Table 1"),
        ("Kembangan Wave", "Kembangan", "BEDOK", "launch page Table 1"),
        ("Merpati Alcove", "Merpati Alcove", "GEYLANG", "launch page Table 1"),
        ("Kallang View", "Kallang View", "KALLANG/WHAMPOA", "launch page Table 1"),
        ("Towner Breeze", "Towner Breeze", "KALLANG/WHAMPOA", "launch page Table 1"),
        ("Crawford Heights", "Crawford", "KALLANG/WHAMPOA", "launch page Table 1")]),
    "2025-02": ("2025-02_annex_a", "hdb_bto_annexes/2025-02_annex_a.pdf", [
        ("Woodlands North Verge", "North Verge", "WOODLANDS", "launch page table"),
        ("Chencharu Vines", "Vines", "YISHUN", "launch page table"),
        ("Chencharu Green", "Green", "YISHUN", "launch page table"),
        ("Stirling Horizon", "Horizon", "QUEENSTOWN", "launch page table"),
        ("Tanjong Rhu Parc Front", "Parc Front", "KALLANG/WHAMPOA", "launch page table")]),
    "2025-07": ("2025-07_annex_a", "hdb_bto_annexes/2025-07_annex_a.pdf", [
        ("Bangkit Breeze", "Bangkit", "BUKIT PANJANG", "launch page table"),
        ("Sembawang Beacon", "Beacon", "SEMBAWANG", "launch page table"),
        ("Simei Symphony", "Symphony", "TAMPINES", "launch page table"),
        ("Woodlands North Grove", "North Grove", "WOODLANDS", "launch page table"),
        ("Alexandra Peaks", "Peaks", "BUKIT MERAH", "launch page table"),
        ("Alexandra Vista", "Vista", "BUKIT MERAH", "launch page table"),
        ("Clementi Emerald", "Emerald", "CLEMENTI", "launch page table"),
        ("Toa Payoh Ascent", "Ascent", "TOA PAYOH", "launch page table")]),
    "2025-10": ("2025-10_annex_a", "hdb_bto_annexes/2025-10_annex_a.pdf", [
        ("Ping Yi Court", "Ping Yi", "BEDOK", "launch page Table 1"),
        ("Teban Heights", "Teban", "JURONG EAST", "launch page Table 1"),
        ("Fernvale Plains", "Fernvale", "SENGKANG", "launch page Table 1"),
        ("Yishun Glade", "Glade", "YISHUN", "launch page Table 1"),
        ("Chencharu Grove", "Chencharu", "YISHUN", "launch page Table 1"),
        ("Oak Ville @ AMK", "Oak Ville", "ANG MO KIO", "launch page Table 1"),
        ("Bishan Terraces", "Bishan", "BISHAN", "launch page Table 1"),
        ("Redhill Peaks", "Redhill", "BUKIT MERAH", "launch page Table 1"),
        ("Berlayar Residences", "Berlayar", "BUKIT MERAH", "launch page Table 1"),
        ("Mount Pleasant Crest", "Mount", "TOA PAYOH", "launch page Table 1")]),
    "2026-02": ("2026-02_annex_a", "hdb_bto_annexes/2026-02_annex_a.pdf", [
        ("Sembawang Voyage", "Voyage", "SEMBAWANG", "launch page Table 1"),
        ("Sembawang Deck", "Deck", "SEMBAWANG", "launch page Table 1"),
        ("Tampines Bliss", "Bliss", "TAMPINES", "launch page Table 1"),
        ("Tampines Nova", "Nova", "TAMPINES", "launch page Table 1"),
        ("Kim Keat Crest", "Kim Keat", "TOA PAYOH", "launch page Table 1"),
        ("Redhill Peaks", "Redhill", "BUKIT MERAH", "launch page Table 1")]),
    "2026-06": ("2026-06_annex_a", "hdb_bto_annexes/2026-06_annex_a.pdf", [
        ("Sembawang Portico", "Portico", "SEMBAWANG", "launch page Table 1"),
        ("Sembawang Brook", "Brook", "SEMBAWANG", "launch page Table 1"),
        ("Woodgrove Acres", "Woodgrove", "WOODLANDS", "launch page Table 1"),
        ("Kebun Baru Ridge", "Ridge", "ANG MO KIO", "launch page Table 1"),
        ("Kebun Baru Breeze", "Breeze", "ANG MO KIO", "launch page Table 1"),
        ("Lakeview Cascadia", "Lakeview", "BISHAN", "launch page Table 1"),
        ("Berlayar Rise", "Berlayar", "BUKIT MERAH", "launch page Table 1")]),
    "2026-11": ("hdb_nov2026_bto_annex_a", "hdb_nov2026_bto_annex_a.pdf", [
        ("Sembawang Anchor", "Anchor", "SEMBAWANG", "inferred: name; the only Sembawang-named project"),
        ("Plantation Dew", "Plantation", "TENGAH", "inferred: Jun 2026 launch page lists the next launch's towns as Bedok, Geylang, Sembawang, Tengah, Toa Payoh, Yishun; Plantation is a Tengah district"),
        ("Chencharu Acres", "Chencharu", "YISHUN", "inferred: same town list; Chencharu projects in Feb and Oct 2025 were Yishun"),
        ("Bayshore Sails", "Sails", "BEDOK", "inferred: Bayshore projects in Oct 2024 were Bedok"),
        ("Bayshore Oasis", "Oasis", "BEDOK", "inferred: Bayshore projects in Oct 2024 were Bedok"),
        ("Merpati Meadow", "Merpati", "GEYLANG", "inferred: Merpati Alcove (Oct 2024) was Geylang; HDB's nearby resale comparables are almost the same (93-96 sqm, $878k-1.08m vs $920k-1.1m); same town list"),
        ("Toa Payoh Hillside", "Hillside", "TOA PAYOH", "inferred: name; same town list")]),
}

FLAT = r"(2-room\s*Flexi|3-room|4-room|5-room|3Gen)"
COMP_FLAT = r"(2-room\s*Fl\s*exi|3-room|4-room|5-room)"
AREA = r"(\d+(?:\s*-\s*\d+)?)"
MONEY = r"\$([\d,]+)\s*-\s*\$([\d,]+)"
num = lambda s: int(s.replace(",", ""))


def flat_norm(s):
    s = " ".join(s.split())
    if s.startswith("2"):
        return "2 ROOM"
    return "3GEN" if s == "3Gen" else s.upper().replace("-", " ")


def supply_section(text):
    start = re.search(r"T\s*able [AB]\(1\)\(a\)", text).start()
    end = text.index("Note:", start)
    return text[start:end]


def join_split_rows(lines):
    out = []
    for l in lines:
        s = l.strip()
        if out and (s.startswith("(with balcony)") or (s.startswith("Flexi") and out[-1].endswith("2-room"))
                    or (re.fullmatch(r"\d.*\$[\d,]+\s*-\s*\$[\d,]+", s) and re.search(r"Flexi\s+\d+$", out[-1]))):
            out[-1] = out[-1] + " " + s
        else:
            out.append(s)
    return out


def parse_supply(text, projects):
    sec = join_split_rows(supply_section(text).splitlines())
    cls, rows, cur, pos = None, [], None, 0
    order = [p for p in projects]
    for line in sec:
        h = re.match(r"(Standard|Plus|Prime) Projects?", line)
        if h:
            cls = h.group(1)
        if pos < len(order) and order[pos][1] in line:
            cur, pos = order[pos], pos + 1
        m = re.search(FLAT + r"\s*(\(with balcony\))?\s+" + AREA + r"\s+" + AREA + r"\s+(\d+)\s+" + MONEY, line)
        if m and cur:
            rows.append(dict(project=cur[0], town_in_data=cur[2], town_basis=cur[3], classification=cls,
                             flat_type=flat_norm(m.group(1)), variant=("balcony" if m.group(2) else
                                 ("flexi_type1" if int(m.group(3).split("-")[0]) <= 42 else "flexi_type2") if m.group(1).startswith("2") else ""),
                             est_floor_area_sqm=m.group(3).replace(" ", ""), internal_floor_area_sqm=m.group(4).replace(" ", ""),
                             units=int(m.group(5)), bto_low=num(m.group(6)), bto_high=num(m.group(7))))
    missing = [p[0] for p in order[pos:]]
    return rows, missing


def waiting_times(text, projects):
    """Waiting months as printed after each project's name in the supply table (raw string)."""
    sec = " ".join(supply_section(text).split())
    out = {}
    for name, tok, *_ in projects:
        i = sec.find(tok)
        tail = sec[i + len(tok): i + len(tok) + 60].replace("~", " ").replace("^^", " ")
        m = re.search(r"(\d{2}(?:\s*\((?:Riviera I)\)\s*\d{2}\s*\(Riviera II\))?(?:\s*/\s*\d{2})?)\s", tail)
        out[name] = re.sub(r"\s+", " ", m.group(1)) if m else ""
    return out


def parse_comparables(text):
    """{(project, flat_type, bto_low, bto_high): (resale_low, resale_high, area_text, lease_years_text)}"""
    flat = " ".join(text.split())
    parts = re.split(r"T\s?able [AB]\(1\)\([b-z]\): Prices of ", flat)[1:]
    out = {}
    for part in parts:
        title = re.match(r"(.+?)(?: \(Excluding Grants\))? and Resale Comparables", part)
        if not title:
            continue
        name = title.group(1).strip()
        lease = re.search(r"about (\d+)(?:\s*(?:to|-)\s*(\d+))?\s*years", part)
        lease_txt = "" if not lease else (lease.group(1) + ("-" + lease.group(2) if lease.group(2) else ""))
        for m in re.finditer(COMP_FLAT + r"\s*(?:\(with balcony\))?\s*" + MONEY + r"\s*\^?\s*\(([\d\s\-–sqm]+)\)\s*(-(?!\s*\$)|" + MONEY + r")", part):
            key = (name, flat_norm(m.group(1).replace("Fl exi", "Flexi")), num(m.group(2)), num(m.group(3)))
            rl = (num(m.group(6)), num(m.group(7))) if m.group(6) else (None, None)
            out[key] = (*rl, " ".join(m.group(4).split()), lease_txt)
    return out


def main(text_dir, out_csv):
    allrows = []
    for launch, (stem, src, projects) in LAUNCHES.items():
        text = (Path(text_dir) / f"{stem}.txt").read_text()
        rows, missing = parse_supply(text, projects)
        waits = waiting_times(text, projects)
        comps = parse_comparables(text)
        flexi = {}
        for r in rows:
            if r["flat_type"] == "2 ROOM":
                lo, hi = flexi.get(r["project"], (10**9, 0))
                flexi[r["project"]] = (min(lo, r["bto_low"]), max(hi, r["bto_high"]))
        for r in rows:
            key = (r["project"], r["flat_type"], r["bto_low"], r["bto_high"])
            if r["flat_type"] == "2 ROOM":   # HDB's comparables table gives one combined 2-room Flexi range per project
                key = (r["project"], "2 ROOM", *flexi[r["project"]])
            c = next((v for k, v in comps.items() if k[1:] == key[1:] and (k[0].startswith(r["project"].split(" @")[0][:10]) or r["project"].startswith(k[0][:10]))), None)
            r.update(launch_month=launch, est_waiting_months_raw=waits.get(r["project"], ""), source_file=src,
                     resale_low=c[0] if c else "", resale_high=c[1] if c else "",
                     resale_area_sqm_text=c[2] if c else "", resale_remaining_lease_years=c[3] if c else "",
                     crosscheck=("matched" if c else "not in comparables table" if r["flat_type"] == "3GEN" or r["variant"] == "balcony"
                                 else "NO MATCH in comparables table"))
        allrows += rows
        print(f"{launch}: {len(rows)} rows, {sum(r['crosscheck']=='matched' for r in rows)} cross-checked, missing projects {missing}")
    cols = ["launch_month", "project", "town_in_data", "classification", "flat_type", "variant", "units", "est_waiting_months_raw",
            "est_floor_area_sqm", "internal_floor_area_sqm", "bto_low", "bto_high", "resale_low", "resale_high",
            "resale_area_sqm_text", "resale_remaining_lease_years", "crosscheck", "town_basis", "source_file"]
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(allrows)


if __name__ == "__main__":
    main(*sys.argv[1:3])
