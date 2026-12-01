# BTO Decision Support

A Singapore-focused tool that helps a household judge whether an upcoming HDB Build-To-Order (BTO) project fits them, compared with buying a resale flat now. GLBL 5053 term project.

**What it claims:** a *market benchmark plus household fit, with BTO prices assumed until HDB publishes them.*
- **Market benchmark:** what comparable resale flats actually sold for (median, range, number of sales, confidence). It is not a predicted "true value" of a flat.
- **Household fit:** affordability (after grants and an HDB loan), waiting time and preferred region for one household. Options that fail a must-have rank last; a weighted score orders the rest.
- **Assumed BTO price:** the lease-matched resale benchmark less a 38% discount, calibrated on seven past HDB launches.
- **Deterministic first:** every number comes from plain Python calculations. An optional AI model only explains the result, and a guardrail checks that every number it writes matches the tools' output.

**Live app:** https://bto-decision-support.streamlit.app (Streamlit Community Cloud, deployed from `main`; it may take up to a minute to wake if nobody has opened it recently).

Tested on macOS with Python 3.12.1. The commands below use macOS/Linux paths; on Windows use `.venv\Scripts\python` instead of `.venv/bin/python`.

---

## 1. Quick start: run the app

To run it locally instead, you need Python 3.12 and git.

```bash
# 1. Get the code
git clone https://github.com/fzulkifli/GLBL-5053-Term-Project.git
cd GLBL-5053-Term-Project

# 2. Create a virtual environment and install the pinned packages
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 3. Check everything works (about 30 seconds; no internet or API key needed)
.venv/bin/python -m pytest tests -q          # expect: 126 passed

# 4. Start the app
.venv/bin/streamlit run app.py
```

The app opens at http://localhost:8501. All the data it needs is in the repository, so nothing else is required. The AI explanation is optional (section 4).

## 2. Using the app

**Sidebar (left):**
1. **Persona:** pick one of two illustrative households (P1 Long-term BTO buyer, P2 Budget-focused resale buyer). They are demo examples, not real households.
2. **Your situation:** change the flat size, monthly income, savings (cash plus CPF Ordinary Account), age of the youngest buyer, preferred town and whether you will live with or near your parents. "Reset to persona defaults" undoes your changes.
3. **What matters most?:** pick a priority preset or move the affordability, waiting and region sliders. Weights are normalised to add up to 1.

**Main page:**
- **Recommendation card:** the top option with its estimated price, cash needed, monthly payment and time to move in.
- **Explain this result:** an AI explanation of the result (needs an API key, see section 4).
- **More:** how the BTO price is estimated, the FAQ, and where the recommendation would change (sensitivity).
- **Compare options** tab: why each option scored as it did, which options meet your must-haves, and official next steps (HDB Flat Portal, grant and loan guides).
- **Details** tab: warnings, grants and the loan breakdown for each option.
- **3D map** tab: the two BTO sites with nearby HDB blocks drawn in 3D. Orange blocks are the resales that set each BTO's estimated 4-room price. Display only; it changes no score.

The tool compares options; it does not search for flats. For your own eligibility, grants and loan, use the official HDB tools linked in the app.

## 3. Reproduce the analysis step by step

Every output below is already committed. Running a step regenerates it; apart from the run date in report headers, the results are identical (checked on 2026-11-28 by rerunning every step in a fresh copy of the repository with a fresh environment).

The steps follow the project's ten stages. Run them from the repository root, in this order:

| Step | Command | What it does | Writes |
|---|---|---|---|
| 1. Clean the data | `.venv/bin/python -m src.clean` | Reads the frozen HDB resale file, validates it, keeps the last 36 months | `data/processed/resales.csv`, `exclusions.csv`, `agent_generated/outputs/cleaning_report.md` |
| 1b. Ten-year history (for the backtest) | `.venv/bin/python -m src.clean --window-months 120 --tag full` | Same rules, all months since 2017 | `data/processed/resales_full.csv`, `cleaning_report_full.md` |
| 2–3. Comparables and benchmark | used by later steps (`src/comparables.py`, `src/benchmark.py`) | Picks comparable resale sales (project streets first, then a widening town ladder; at least 30 sales) and computes the all-leases and lease-matched (> 80 years left) benchmarks | no file |
| Discount backtest | `.venv/bin/python -m src.backtest` | Calibrates the BTO discount on seven HDB launches, holding out one launch at a time | `agent_generated/outputs/backtest_results.csv`, `backtest_report.md` |
| 4. Household economics | `.venv/bin/python -m src.household` | Price, grants, loan, cash needed and must-haves for each persona and option | prints a table |
| 5. Scoring | `.venv/bin/python -m src.scoring` (optional `--affordability W --waiting W --region W`) | Ranks the options; default weights 0.4 / 0.3 / 0.3 in `config/scoring.yaml` | prints the ranking |
| 6. Sensitivity | `.venv/bin/python -m src.sensitivity` | Changes one assumption at a time and finds where the top option flips | `agent_generated/outputs/sensitivity_report.md` |
| Stress test | `.venv/bin/python -m scripts.stress_test` | Runs 17 scenarios through the app (S1 to S17) | prints results (verdicts in `agent_generated/analysis/stress_test_2026-11.md`) |
| 3D map data | `.venv/bin/python -m src.map3d` | Rebuilds the map extracts from the raw map files (section 5) | `data/processed/map3d/` |
| 7. App | `.venv/bin/streamlit run app.py` | The interface | — |
| 8–10. Agent, guardrails, evaluation | section 4 | AI explanation and its evaluation | — |

All assumptions (grant amounts, income ceilings, loan terms, the BTO discount, floor areas, scoring weights) live in `config/`, each with its source and date. None is hard-coded in the logic.

## 4. Optional: the AI explanation and evaluation

The AI parts call a model (Claude Haiku 4.5) through [OpenRouter](https://openrouter.ai/). The ranking never depends on them.

1. Get an OpenRouter API key.
2. Copy the template and add your key: `cp .env.example .env`, then edit `.env` so it reads `OPENROUTER_API_KEY=your-key`. `.env` is gitignored; never commit it.
3. Use it:
   - In the app: click **Explain this result**.
   - From the command line: `.venv/bin/python -m src.agent --persona P1 --question "Should we wait for the BTO?"`
   - Evaluation (stage 10): `.venv/bin/python -m src.evaluate --estimate` prints the worst-case cost first; `.venv/bin/python -m src.evaluate` runs it and writes `agent_generated/outputs/evaluation_report.md`. `--rescore` re-scores saved answers with no AI calls.

**Cost controls:** every response is cached in `data/llm_cache/` (a repeated question costs nothing), every call is logged in `logs/llm_usage.jsonl`, and the code refuses any call that could take total spend past **$2.00** (`config/llm.yaml`). The total counts the spend already in the committed log (about $0.56), so roughly $1.44 of budget remains for new calls.

`src/guardrails.py` checks every number in an AI answer against the tools' output and flags or refuses answers that contain numbers no tool produced.

## 5. Rebuilding the 3D map from the raw data

The app's map reads small committed extracts in `data/processed/map3d/`, so **you do not need this step to run the app.** It is only needed to rebuild the extracts from the original data.

Three of the four raw files are in the repository (`raw_materials/data_gov_sg_2026-11-22/`). The fourth, the URA Master Plan 2019 land-use layer (174 MB), is too large for GitHub. To add it:

1. Download the GeoJSON from data.gov.sg: https://data.gov.sg/datasets/d_90d86daa5bfaa371668b84fa5f01424f/view
2. Save it, unchanged, as `raw_materials/data_gov_sg_2026-11-22/ura_mp2019_land_use.geojson` (it is gitignored).
3. Run `.venv/bin/python -m src.map3d`. Add `--html map.html` to also write a standalone map page, and `--focus BDK01` or `--focus SBW01` to centre it on one site.

The script checks each raw file's SHA-256 fingerprint against `config/map3d.yaml`. data.gov.sg serves only the latest version of a dataset, so if the Master Plan file has been updated since 22 Nov 2026 the check stops with an error. In that case the committed extracts remain the exact reproduction of the map.

## 6. Data sources

All raw files are in `raw_materials/`, unmodified, and listed in `PROVENANCE.md` with source URL, retrieval date and SHA-256 hash.

- **HDB resale flat prices** (data.gov.sg, 243,176 sales, Jan 2017 to Oct 2026), frozen on 20 Oct 2026. The tool never downloads live data.
- **HDB BTO launch annexes and press releases** (Oct 2024 to Nov 2026): indicative prices for the discount backtest and subsidy recovery rates.
- **HDB and CPF grant and loan pages** (saved 21 Oct 2026): grant amounts, income ceilings, loan rate and limits.
- **3D map:** HDB Existing Building, HDB Property Information, LTA MRT Station Exit and URA Master Plan 2019 Land Use (data.gov.sg, 22 Nov 2026). Sembawang Anchor's site was located with HDB's site graphic (Straits Times graphics).
- **BTO projects** (`agent_generated/curated_data/bto_projects.csv`): two live Nov 2026 projects, Bayshore Oasis (Bedok) and Sembawang Anchor, hand-entered with source URLs.

## 7. Repository layout

| Path | Contents |
|---|---|
| `app.py` | The Streamlit app |
| `src/` | Pipeline modules: `clean`, `comparables`, `benchmark`, `household`, `scoring`, `sensitivity`, `backtest`, `map3d`, and the AI parts `llm`, `agent`, `guardrails`, `evaluate` |
| `config/` | All assumptions and settings, each with source and status |
| `data/processed/` | Cleaned data and map extracts (generated) |
| `data/llm_cache/`, `logs/` | Cached AI responses, usage and provenance logs |
| `raw_materials/` | Unmodified source data (read-only by convention) |
| `agent_generated/` | AI-written planning, analysis, curated data, reports and records, each with a provenance header |
| `notes_human/` | The author's own notes |
| `scripts/` | Stress test; `scripts/annex/` rebuilds the BTO launch price table from HDB's PDFs (needs `pypdf`, see its README) |
| `tests/` | pytest suite (126 tests) |
| `PROVENANCE.md` | Where every file came from |

## 8. Limitations

The main ones (details in `agent_generated/records/failure_log.md`, `agent_generated/analysis/evaluation_findings.md`, `agent_generated/outputs/backtest_report.md` and `agent_generated/analysis/benchmark_location_observation.md`):
- BTO prices are estimates until HDB publishes them; the 38% discount is one number for all towns and project classes.
- Comparables are chosen by street, town and remaining lease, not by distance to the site, so the benchmark can rest on flats some distance away.
- Two illustrative personas and two BTO projects; commute, amenities, value at the end of the minimum occupation period and "wait for the next launch" are not modelled.
- Grant and loan rules are simplified (first-timer families, HDB loan only) and some figures are still unverified.
- The Bayshore Oasis site outline on the 3D map is approximate and unconfirmed.

---

Drafted by Claude Code (Anthropic), based on the direction of Farezuan Bin Zulkifli
