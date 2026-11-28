"""Standalone preview of the Bayshore 3D site map (not linked from app.py).

AI-generated (Claude Code), 2026-11-22, branch feature/bayshore-3d-map.
Run `python -m src.map3d` first, then `streamlit run map_preview.py`.
"""
import json
from pathlib import Path

import streamlit as st

from src.map3d import ROOT, build_deck, load_config

st.set_page_config(page_title="Bayshore 3D map (preview)", layout="wide")
processed = ROOT / load_config()["processed_dir"]
st.title("Bedok (Bayshore): 3D site map")
st.caption("Preview for review. Display only; not part of the scoring.")

if not (processed / "meta.json").exists():
    st.error("Run `python -m src.map3d` first to build the map extracts.")
    st.stop()

meta = json.loads((processed / "meta.json").read_text())
views = {"Both sites": None} | {s["label"]: s["project_id"] for s in meta["sites"]}
choice = st.segmented_control("View", list(views), default="Both sites")
st.pydeck_chart(build_deck(processed, views.get(choice)), height=640)

lines = []
for s in meta["sites"]:
    bm = s["benchmark"]
    where = (f"street step ({', '.join(bm['streets'])})" if bm["step"] == "street"
             else f"town ladder, step `{bm['step']}` ({', '.join(t.title() for t in bm['towns_used'])})")
    site = ("site not located yet, no outline" if not s.get("site_objectid") else
            f"URA MP2019 parcel {s['site_objectid']}, "
            + ("matched to HDB's site graphic (boundary approximate)" if s.get("site_confirmed")
               else "UNCONFIRMED nearest parcel; faint outlines are alternatives"))
    lines.append(
        f"- **{s['label']}:** {bm['n']} resales in {bm['blocks']} orange blocks set the "
        f"{bm['flat_type'].lower()} BTO price: more than {bm['lease_min_years']} years of lease left, "
        f"{where}, median ${bm['median']:,.0f}, as of {bm['as_of']}. "
        f"Blocks not found on the map: {bm['blocks_missing']}. Site: {site}.")
st.markdown("\n".join(lines + [
    f"- **Grey-blue blocks:** other HDB buildings within {meta['radius_m']} m of each site's station, "
    "for context. Height = max floor level x 3 m (assumed). Hover any block for details.",
    "- **Orange outlines:** BTO sites (Master Plan 2019 parcels, so boundaries are approximate).",
    "- **Red points:** MRT stations (mean of exit locations, LTA).",
    "- Same benchmark call as the main tool. Sources: data.gov.sg (HDB Existing Building, "
    "HDB Property Information, LTA MRT Station Exit, URA MP2019 Land Use); resale data as in the "
    "main tool. Basemap: CARTO / OpenStreetMap.",
]))
