"""Standalone preview of the Bayshore 3D site map (not linked from app.py).

AI-generated (Claude Code), 2026-11-22, branch feature/bayshore-3d-map.
Run `python -m src.map3d` first, then `streamlit run map_preview.py`.
"""
import json
from pathlib import Path

import streamlit as st

from src.map3d import ROOT, build_deck, legend_markdown, load_config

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

st.markdown(legend_markdown(meta))
