# 3D site map: renders

> **Provenance:** AI-generated (Claude Code), 2026-11-22; updated 2026-11-28. Written by `src/map3d.py` from `data/processed/map3d/` (itself from four data.gov.sg datasets and the tool's own benchmark call). Display only. Shown in the app's "3D map" tab since 2026-11-28.

| File | What it is |
|---|---|
| `both_sites.html` | Interactive pydeck map, both BTO projects in one render (opens on the overview; scroll to zoom, right-drag to tilt, hover for details). Needs internet for the basemap and deck.gl scripts |
| `both_sites.png`, `bayshore_oasis_BDK01.png`, `sembawang_anchor_SBW01.png` | Headless screenshots of the overview and each site. The basemap often fails to load in headless Chrome, so some show blocks on a blank background |
| `sembawang_user_screenshot_2026-11-22.png` | The user's own screenshot of the Sembawang view (browser render with basemap), which prompted the observation in `../../analysis/benchmark_location_observation.md` |

**Legend:** orange blocks = the resales that set each project's 4-room BTO price (lease-matched benchmark, same call as `src/household.py`); grey-blue = other HDB blocks near each site; orange outline = site (URA Master Plan 2019 parcel, approximate); faint outlines = alternative parcels while a site is unconfirmed; red points = MRT stations. Height = max floor level x 3 m (assumed).

**Regenerate:** `.venv/bin/python -m src.map3d --html agent_generated/outputs/map3d/both_sites.html` (add `--focus BDK01` or `--focus SBW01` to centre on one site). Needs the raw files in `raw_materials/data_gov_sg_2026-11-22/` (or `--raw-dir`). In the app: `.venv/bin/streamlit run app.py`, tab "3D map".

**Site status:** Bayshore Oasis = parcel 342326, unconfirmed (nearest GPR 3.5 parcel to Bayshore MRT). Sembawang Anchor = parcel 345966, matched by shape and landmarks to HDB's site graphic (Straits Times graphics, via sg.news.yahoo.com, supplied by the user).
