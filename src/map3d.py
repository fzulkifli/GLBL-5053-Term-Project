"""3D site map for the Bedok (Bayshore) BTO: extract step and pydeck builder.

AI-generated (Claude Code), 2026-11-22, on branch feature/bayshore-3d-map.
Display only; nothing here feeds the benchmark, economics or scoring.
Derives from four data.gov.sg datasets (see config/map3d.yaml, PROVENANCE.md).

Run `python -m src.map3d` to write small extracts to data/processed/map3d/;
the app's "3D map" tab reads them.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "map3d.yaml"


def load_config(path: Path = CONFIG) -> dict:
    return yaml.safe_load(path.read_text())


# ---------- geometry helpers (no shapely; small distances near the equator) ----------

def distance_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Equirectangular distance in metres between (lon, lat) points."""
    lat = math.radians((a[1] + b[1]) / 2)
    dx = (a[0] - b[0]) * 111_320 * math.cos(lat)
    dy = (a[1] - b[1]) * 110_574
    return math.hypot(dx, dy)


def outer_rings(geometry: dict) -> list[list[list[float]]]:
    """Outer ring of each polygon in a Polygon or MultiPolygon."""
    if geometry["type"] == "Polygon":
        return [geometry["coordinates"][0]]
    if geometry["type"] == "MultiPolygon":
        return [poly[0] for poly in geometry["coordinates"]]
    return []


def ring_centre(ring: list[list[float]]) -> tuple[float, float]:
    """Vertex mean of a ring (closing vertex dropped). Good enough for filtering."""
    pts = ring[:-1] if len(ring) > 1 and ring[0] == ring[-1] else ring
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def _strip_z(ring):
    return [[p[0], p[1]] for p in ring]


# ---------- MRT stations ----------

def station_points(exits_geojson: dict) -> list[dict]:
    """One point per station: the mean of its exits."""
    by_name: dict[str, list] = defaultdict(list)
    for f in exits_geojson["features"]:
        by_name[f["properties"]["STATION_NA"]].append(f["geometry"]["coordinates"][:2])
    out = []
    for name, pts in sorted(by_name.items()):
        out.append({
            "name": name.title().replace("Mrt", "MRT").replace("Lrt", "LRT"),
            "station_na": name,
            "lon": sum(p[0] for p in pts) / len(pts),
            "lat": sum(p[1] for p in pts) / len(pts),
            "n_exits": len(pts),
        })
    return out


# ---------- footprints joined to floor counts ----------

def street_code_map(footprints: list[dict], property_rows: list[dict],
                    min_share: float = 0.5) -> dict[str, str]:
    """Map footprint ST_COD to property-table street name by block-number overlap.

    The footprint layer has street codes, the property table has street names,
    and no published key links them. For each code, the street whose block
    numbers cover the largest share of that code's blocks wins, if the share is
    at least `min_share` and the best street is unique.
    """
    code_blocks: dict[str, set] = defaultdict(set)
    for f in footprints:
        p = f["properties"]
        if p.get("ST_COD") and p.get("BLK_NO"):
            code_blocks[p["ST_COD"]].add(p["BLK_NO"].strip().upper())
    street_blocks: dict[str, set] = defaultdict(set)
    for r in property_rows:
        street_blocks[r["street"].strip().upper()].add(r["blk_no"].strip().upper())
    # inverted index: block number -> streets having it
    blk_streets: dict[str, list] = defaultdict(list)
    for s, blks in street_blocks.items():
        for b in blks:
            blk_streets[b].append(s)

    mapping = {}
    for code, blks in code_blocks.items():
        votes = Counter(s for b in blks for s in blk_streets.get(b, []))
        if not votes:
            continue
        ranked = votes.most_common(2)
        best, n = ranked[0]
        tie = len(ranked) > 1 and ranked[1][1] == n
        if not tie and n / len(blks) >= min_share:
            mapping[code] = best
    return mapping


def select_buildings(footprints: list[dict], property_rows: list[dict],
                     centres: list[tuple[float, float]], radius_m: float,
                     storey_height_m: float, include_keys: set | None = None) -> tuple[list[dict], dict]:
    """Footprints within radius_m of any centre, plus any whose (blk, street) is in
    include_keys (benchmark blocks further away), with floors and height.

    Returns (records, stats). Unmatched footprints keep floors=None and are
    drawn flat so a reviewer can see them; they are counted in stats.
    """
    include_keys = include_keys or set()
    code_to_street = street_code_map(footprints, property_rows)
    info = {(r["street"].strip().upper(), r["blk_no"].strip().upper()): r for r in property_rows}
    records, matched, unmatched = [], 0, 0
    for f in footprints:
        p = f["properties"]
        street = code_to_street.get(p.get("ST_COD"))
        blk = str(p.get("BLK_NO", "")).strip().upper()
        for ring in outer_rings(f["geometry"]):
            rc = ring_centre(ring)
            if (blk, street) not in include_keys and all(distance_m(rc, c) > radius_m for c in centres):
                continue
            row = info.get((street, blk)) if street else None
            floors = int(row["max_floor_lvl"]) if row and row["max_floor_lvl"].isdigit() else None
            matched += floors is not None
            unmatched += floors is None
            records.append({
                "blk_no": p.get("BLK_NO"),
                "street": street or f"(code {p.get('ST_COD')})",
                "floors": floors,
                "year_completed": row["year_completed"] if row else None,
                "height_m": floors * storey_height_m if floors else 0.0,
                "polygon": _strip_z(ring),
            })
    return records, {"matched": matched, "unmatched": unmatched}


# ---------- BTO site parcel ----------

def site_parcel(land_use: dict, centre: tuple[float, float], gpr: str,
                objectid: int | None = None, search_m: float = 400) -> dict:
    """The URA MP2019 residential parcel used as the site outline.

    If objectid is given, use that parcel; otherwise the residential parcel with
    the given GPR whose centre is nearest `centre` (within search_m).
    """
    best = None
    for f in land_use["features"]:
        p = f["properties"]
        if objectid is not None:
            if p.get("OBJECTID") != objectid:
                continue
        elif p.get("LU_DESC") != "RESIDENTIAL" or str(p.get("GPR")) != gpr:
            continue
        for ring in outer_rings(f["geometry"]):
            d = distance_m(ring_centre(ring), centre)
            if (objectid is not None or d <= search_m) and (best is None or d < best["distance_m"]):
                best = {"objectid": p.get("OBJECTID"), "lu_desc": p.get("LU_DESC"),
                        "gpr": p.get("GPR"), "area_sqm": p.get("SHAPE.AREA"),
                        "distance_m": round(d), "polygon": _strip_z(ring)}
    if best is None:
        raise ValueError("No matching land-use parcel found for the site outline")
    return best


def candidate_parcels(land_use: dict, centre: tuple[float, float], gpr: str,
                      search_m: float = 400) -> list[dict]:
    """All residential parcels with this GPR within search_m: the possible BTO sites."""
    out = []
    for f in land_use["features"]:
        p = f["properties"]
        if p.get("LU_DESC") != "RESIDENTIAL" or str(p.get("GPR")) != gpr:
            continue
        for ring in outer_rings(f["geometry"]):
            d = distance_m(ring_centre(ring), centre)
            if d <= search_m:
                out.append({"objectid": p.get("OBJECTID"), "gpr": p.get("GPR"),
                            "area_sqm": p.get("SHAPE.AREA"), "distance_m": round(d),
                            "polygon": _strip_z(ring)})
    return sorted(out, key=lambda c: c["distance_m"])


# ---------- benchmark overlay ----------

def benchmark_blocks(project_id: str, flat_type: str) -> tuple[dict, dict]:
    """Per-block sale counts behind the tool's BTO price for one project row.

    Mirrors src/household.py: select_comparables with the project's town,
    nearby_streets, assumed floor area and the lease-matched filter (the set
    that prices the BTO). Returns ({(blk, street): n_sales}, summary).
    """
    from src.comparables import load_config as load_comp_config
    from src.comparables import load_resales, select_comparables
    from src.household import load_projects

    row = next((p for p in load_projects()
                if p["project_id"] == project_id and p["flat_type"] == flat_type), None)
    if row is None:
        raise ValueError(f"No {flat_type} row for {project_id} in bto_projects.csv")
    cfg = load_comp_config()
    streets = [s for s in row["nearby_streets"].split(";") if s] or None
    area = float(row["floor_area_sqm_assumed"])
    min_years = cfg["lease_matched_min_years"]
    res = select_comparables(load_resales(), row["town"], flat_type, area, cfg,
                             min_remaining_lease_years=min_years, streets=streets)
    comp = res.comparables
    grouped = comp.groupby([comp["block"].astype(str).str.upper(), comp["street_name"].str.upper()]).size()
    counts = {(blk, street): int(n) for (blk, street), n in grouped.items()}
    summary = {"project_id": project_id, "hdb_project_name": row.get("hdb_project_name", ""),
               "town": row["town"], "flat_type": flat_type, "area_sqm": area, "streets": streets,
               "lease_min_years": min_years, "n": res.n, "step": res.step,
               "confidence": res.confidence, "towns_used": res.towns_used,
               "median": float(comp["resale_price"].median()) if res.n else None,
               "as_of": res.as_of, "blocks": len(counts)}
    return counts, summary


def tag_buildings(buildings: list[dict], counts_by_project: dict[str, dict]) -> dict:
    """Mark each building with the project whose BTO price its resales feed (if any).

    Returns, per project, how many of its benchmark blocks were found on the map.
    """
    owner = {key: (pid, n) for pid, counts in counts_by_project.items() for key, n in counts.items()}
    seen: dict[str, set] = defaultdict(set)
    for b in buildings:
        key = (str(b["blk_no"]).upper(), b["street"])
        pid, n = owner.get(key, (None, 0))
        b["benchmark_project"], b["n_sales"] = pid, n
        if pid:
            seen[pid].add(key)
    return {pid: {"blocks_on_map": len(seen[pid]),
                  "blocks_missing": len(counts) - len(seen[pid]),
                  "sales_missing": sum(n for k, n in counts.items() if k not in seen[pid])}
            for pid, counts in counts_by_project.items()}


# ---------- extract step ----------

def sha256_of(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_hashes(files: dict[str, Path], expected: dict[str, str]) -> None:
    """Stop if a raw file differs from the version the map was built from."""
    bad = [f"{p.name} (expected {expected[k][:12]}..., got {sha256_of(p)[:12]}...)"
           for k, p in files.items() if k in expected and sha256_of(p) != expected[k]]
    if bad:
        raise ValueError("Raw file differs from the 2026-11-22 version (data.gov.sg may have "
                         "updated it): " + "; ".join(bad) + ". The committed extracts in "
                         "data/processed/map3d/ still reproduce the original map.")

def extract(cfg: dict, raw_dir: Path | None = None) -> dict:
    raw = raw_dir or ROOT / cfg["raw_dir"]
    files = {k: raw / v for k, v in cfg["files"].items()}
    missing = [str(p) for p in files.values() if not p.exists()]
    if missing:
        raise FileNotFoundError("Missing raw files (download steps: README section 5, config/map3d.yaml). "
                                "The app does not need them; they only rebuild data/processed/map3d/: "
                                + ", ".join(missing))
    check_hashes(files, cfg.get("sha256", {}))

    stations = station_points(json.loads(files["mrt_exits"].read_text()))
    by_name = {s["station_na"]: s for s in stations}
    counts_by_project, sites_meta = {}, []
    for site_cfg in cfg["sites"]:
        st = by_name[site_cfg["centre_station"]]
        counts, summary = benchmark_blocks(site_cfg["project_id"], cfg["benchmark_flat_type"])
        counts_by_project[site_cfg["project_id"]] = counts
        sites_meta.append({**site_cfg, "centre": (st["lon"], st["lat"]), "benchmark": summary})

    land_use = json.loads(files["land_use"].read_text())
    outlines, candidates = [], []
    for sm in sites_meta:
        sp = sm.get("site_parcel")
        if not sp:   # site not located yet: no outline
            sm["site_objectid"] = None
            continue
        site = site_parcel(land_use, sm["centre"], sp["gpr"], sp.get("objectid"))
        site.update(label=sm["label"], project_id=sm["project_id"])
        outlines.append(site)
        sm["site_objectid"], sm["site_distance_m"] = site["objectid"], site["distance_m"]
        sm["site_confirmed"] = sp.get("objectid") is not None
        if not sm["site_confirmed"]:   # show the alternatives only while unconfirmed
            for c in candidate_parcels(land_use, sm["centre"], sp["gpr"]):
                if c["objectid"] != site["objectid"]:
                    candidates.append({**c, "project_id": sm["project_id"]})
        sm["centre"] = ring_centre(site["polygon"])   # view and radius on the site itself

    with files["property_info"].open(newline="") as fh:
        prop = list(csv.DictReader(fh))
    footprints = json.loads(files["buildings"].read_text())["features"]
    keys = {k for c in counts_by_project.values() for k in c}
    centres = [s["centre"] for s in sites_meta]
    buildings, stats = select_buildings(footprints, prop, centres, cfg["radius_m"],
                                        cfg["storey_height_m"], keys)
    coverage = tag_buildings(buildings, counts_by_project)

    for sm in sites_meta:
        sm["benchmark"].update(coverage[sm["project_id"]])

    # stations near any site, plus any station within 1 km of a benchmark block
    bench_pts = [ring_centre(b["polygon"]) for b in buildings if b["benchmark_project"]]
    near = [s for s in stations
            if any(distance_m((s["lon"], s["lat"]), c) <= cfg["radius_m"] * 2 for c in centres)
            or any(distance_m((s["lon"], s["lat"]), q) <= 1000 for q in bench_pts)]

    out = ROOT / cfg["processed_dir"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "buildings.json").write_text(json.dumps(buildings))
    (out / "stations.json").write_text(json.dumps(near, indent=1))
    (out / "sites.json").write_text(json.dumps(outlines, indent=1))
    (out / "candidates.json").write_text(json.dumps(candidates, indent=1))
    meta = {"radius_m": cfg["radius_m"], "buildings": len(buildings), **stats,
            "stations": [s["name"] for s in near], "sites": sites_meta}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    return meta


# ---------- pydeck ----------

BENCH_COLOUR = [235, 120, 20, 235]    # orange: resales that set a BTO price
OTHER_COLOUR = [150, 170, 195, 150]   # grey-blue: context
UNMATCHED_COLOUR = [160, 160, 160, 160]


def view_for(meta: dict, focus: str | None = None):
    """Camera on one site (project_id) or framing all sites (None)."""
    import pydeck as pdk
    sites = meta["sites"]
    if focus:
        c = next(s["centre"] for s in sites if s["project_id"] == focus)
        return pdk.ViewState(longitude=c[0], latitude=c[1], zoom=14.6, pitch=50, bearing=-20)
    lons = [s["centre"][0] for s in sites]
    lats = [s["centre"][1] for s in sites]
    return pdk.ViewState(longitude=sum(lons) / len(lons), latitude=sum(lats) / len(lats),
                         zoom=11.6, pitch=35, bearing=0)


def build_deck(processed_dir: Path, focus: str | None = None):
    import pydeck as pdk

    buildings = json.loads((processed_dir / "buildings.json").read_text())
    stations = json.loads((processed_dir / "stations.json").read_text())
    outlines = json.loads((processed_dir / "sites.json").read_text())
    candidates = json.loads((processed_dir / "candidates.json").read_text())
    meta = json.loads((processed_dir / "meta.json").read_text())
    names = {s["project_id"]: s["label"] for s in meta["sites"]}
    for c in candidates:
        c["tip"] = (f"Other candidate parcel {c['objectid']} near {names[c['project_id']]} "
                    f"(GPR {c['gpr']}, {c['distance_m']} m from the station)")
    for b in buildings:
        pid = b.get("benchmark_project")
        bench_line = (f"<br/><b>Sets the {names[pid]} BTO price:</b> {b['n_sales']} resales"
                      if pid else "<br/>Not in a BTO price benchmark")
        b["tip"] = (f"Blk {b['blk_no']} {b['street']}<br/>"
                    + (f"{b['floors']} storeys, built {b['year_completed']}" if b["floors"]
                       else "floor count not matched") + bench_line)
        b["color"] = (UNMATCHED_COLOUR if not b["floors"] else BENCH_COLOUR if pid else OTHER_COLOUR)
    for s in stations:
        s["tip"] = s["name"]
    for o in outlines:
        status = next(s.get("site_confirmed") for s in meta["sites"] if s["project_id"] == o["project_id"])
        o["tip"] = (f"{o['label']}: {'site matched to HDB graphic' if status else 'site UNCONFIRMED'}"
                    f"<br/>URA MP2019 parcel {o['objectid']}, GPR {o['gpr']} (approximate boundary)")
    labels = [{"name": s["label"] if s.get("site_objectid") else f"{s['label']}: site not located",
               "lon": s["centre"][0], "lat": s["centre"][1]} for s in meta["sites"]]

    layers = [
        pdk.Layer("PolygonLayer", candidates, get_polygon="polygon", filled=True, stroked=True,
                  get_fill_color=[230, 150, 30, 25], get_line_color=[230, 150, 30, 150],
                  line_width_min_pixels=1, pickable=True),
        pdk.Layer("PolygonLayer", outlines, get_polygon="polygon", filled=True, stroked=True,
                  get_fill_color=[230, 90, 30, 90], get_line_color=[230, 90, 30, 255],
                  line_width_min_pixels=3, pickable=True),
        pdk.Layer("PolygonLayer", buildings, get_polygon="polygon", extruded=True,
                  get_elevation="height_m", wireframe=False, pickable=True,
                  get_fill_color="color"),
        pdk.Layer("ScatterplotLayer", stations, get_position=["lon", "lat"], get_radius=45,
                  radius_min_pixels=5, get_fill_color=[200, 30, 60, 240], pickable=True),
        pdk.Layer("TextLayer", stations, get_position=["lon", "lat"], get_text="name",
                  get_size=12, get_pixel_offset=[0, -16], get_color=[40, 40, 40]),
        pdk.Layer("TextLayer", labels, get_position=["lon", "lat"], get_text="name",
                  get_size=16, get_pixel_offset=[0, 22], get_color=[180, 70, 10],
                  font_weight=700),
    ]
    return pdk.Deck(layers=layers, initial_view_state=view_for(meta, focus), map_provider="carto",
                    map_style="light", tooltip={"html": "{tip}"})


def legend_markdown(meta: dict) -> str:
    """Legend and per-site benchmark summary for the app's 3D map tab.

    Dollar signs are escaped so Streamlit Markdown does not read them as LaTeX.
    """
    lines = []
    for s in meta["sites"]:
        bm = s["benchmark"]
        where = (f"street step ({', '.join(bm['streets'])})" if bm["step"] == "street"
                 else f"whole-town step `{bm['step']}` ({', '.join(t.title() for t in bm['towns_used'])})")
        site = ("site not located yet, no outline" if not s.get("site_objectid") else
                f"Master Plan 2019 parcel {s['site_objectid']}, "
                + ("matched to HDB's site graphic (boundary approximate)" if s.get("site_confirmed")
                   else "unconfirmed nearest parcel; faint outlines are alternatives"))
        lines.append(
            f"- **{s['label']}:** {bm['n']} resales in {bm['blocks']} orange blocks set the "
            f"{bm['flat_type'].lower().replace(' ', '-')} BTO price (more than {bm['lease_min_years']} years of lease left, "
            f"{where}, median \\${bm['median']:,.0f}, sales to {bm['as_of']}). Site: {site}.")
    return "\n".join(lines + [
        f"- **Grey-blue blocks:** other HDB buildings within {meta['radius_m']:,} m of each site, for context. "
        "Height = top floor x 3 m (assumed). Hover any block for details.",
        "- **Red points:** MRT stations.",
        "- Sources: data.gov.sg (HDB Existing Building, HDB Property Information, LTA MRT Station Exit, "
        "URA Master Plan 2019 Land Use) and the resale data the tool uses. Basemap: CARTO / OpenStreetMap.",
    ])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw-dir", type=Path, help="override raw_dir from config/map3d.yaml")
    ap.add_argument("--html", help="also write a standalone HTML map to this path")
    ap.add_argument("--focus", help="project_id to centre the HTML map on (default: frame all sites)")
    args = ap.parse_args()
    cfg = load_config()
    meta = extract(cfg, args.raw_dir)
    print(json.dumps(meta, indent=1))
    if args.html:
        build_deck(ROOT / cfg["processed_dir"], args.focus).to_html(args.html, open_browser=False)
        print("wrote", args.html)


if __name__ == "__main__":
    main()
