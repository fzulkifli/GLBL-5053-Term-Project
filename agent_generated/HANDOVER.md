# Handover: current state

> **Provenance:** AI-generated (Claude Code). Last updated 2026-11-22 (end of session 6). Overwritten at the end of every session, so it always reflects now. Derives from the work in this repo; older snapshots are in `archive/`. Read this, then [../CLAUDE.md](../CLAUDE.md) and [../PROVENANCE.md](../PROVENANCE.md).

## START HERE: status at the end of session 6 (2026-11-22)
**Session 6 built a standalone 3D site map on branch `feature/bayshore-3d-map`, kept out of `app.py` until the user decides how to integrate it (next session).** Nothing from this session is committed: the user stopped the first commit to see the render, and the session ended without one. The user's own uncommitted edits to `app.py` and `CLAUDE.md` (from before session 6) are in the working tree too; do not stage them with the map files. 124 tests pass.

**The map** (renders and README in `agent_generated/outputs/map3d/`):
- pydeck, one render with both BTO projects: HDB footprints (data.gov.sg) extruded by max floor level x 3 m (assumed); **orange blocks = the resales that set each 4-room BTO price**, reproducing the `src/household.py` lease-matched call (tests check median and n); grey-blue = other blocks within 1.2 km; MRT stations as points; site outlines from URA Master Plan 2019 parcels.
- BDK01 Bayshore Oasis: 52 sales, 7 blocks, street step, median $985,444. Site = parcel 342326, **unconfirmed** (nearest GPR 3.5 parcel to Bayshore MRT; alternatives drawn faintly).
- SBW01 Sembawang Anchor: 236 sales, 69 blocks (67 on the map), town step `tight`, median $650,000. Site = parcel 345966, matched to HDB's site graphic (user-supplied Straits Times screenshot).
- Code: `src/map3d.py` (extract + deck), `config/map3d.yaml`, `tests/test_map3d.py`, extracts in `data/processed/map3d/`; shown in the app's "3D map" tab (the separate preview page was removed in the clean-up). Command: `.venv/bin/python -m src.map3d [--raw-dir DIR] [--html PATH] [--focus BDK01|SBW01]` (in CLAUDE.md).
- Footprints have street codes, the property table street names; no published key, so `street_code_map` learns it from block-number overlap (92% of footprints nationwide).

**Model observation from the map** (`analysis/benchmark_location_observation.md`; user: an observation, not a failure-log item): the BTO price benchmark selects by lease, not location. Near both sites the blocks are too old for the > 80-year filter, so Sembawang's price comes mostly from 2015-2020 blocks around Canberra, about 2 km away. Ties into next steps 5 to 7.

**Waiting on the user:**
1. **Copy the raw files into `raw_materials/`** (Claude is denied writes there). They are only in the session scratchpad, which can be wiped; registered in PROVENANCE.md with SHA-256 as "pending copy". If the scratchpad is gone, re-download the four data.gov.sg datasets (ids in `config/map3d.yaml`) and check the hashes; the Sembawang graphic would need the user again.
   `mkdir -p raw_materials/data_gov_sg_2026-11-22 && cp /private/tmp/claude-501/-Users-fazzy-Desktop-GLBL-5053-Term-Project/fc8a4ab5-f64a-4b3f-9919-e06f250a1591/scratchpad/downloads/* raw_materials/data_gov_sg_2026-11-22/ && cp /private/tmp/claude-501/-Users-fazzy-Desktop-GLBL-5053-Term-Project/fc8a4ab5-f64a-4b3f-9919-e06f250a1591/images/3.png raw_materials/sembawang_anchor_site_graphic_2026-11-22.png`
2. **Decide how (and whether) to integrate the map into the tool**, then commit the branch and merge.
3. Confirm the Bayshore Oasis parcel (a site graphic like the Sembawang one would settle it).
4. Carried over from session 5: save the Nov 2026 launch page (recovery rates, amenities); say when to start the presentation (step 7); the open decisions in Next steps 4 and 5.

**Session practice:** credits are limited; update this section after every step. Update `progress_log.md` and `failure_log.md` only when the user asks.

### Session 5 summary (2026-11-14 to 15)
Plan executed: `agent_generated/planning/fable_followup.md`, steps 0 to 6 done; step 7 (presentation) on hold until the user says; step 8 (wrap-up, `git push`) follows. GitHub `origin` is many commits behind. Changes (details in `records/progress_log.md`, `records/failure_log.md` F21 to F31): discount backtest over seven launches (4-room Standard median 37.6%, IQR 32.9% to 41.0%; tool uses 0.38, band 0.33 to 0.41); income-ceiling must-have; 5% rule; CPF lease warning; Proximity Housing Grant; fifth option "resale elsewhere"; live projects BDK01 Bayshore Oasis (Plus) and SBW01 Sembawang Anchor (Standard); app redesign; stress test (13 pass, 2 partial, 2 fixed).

## What the tool claims (framing, agreed with the user 2026-10-22)
**Market benchmark plus household fit, with BTO prices assumed until HDB publishes them.** Use this wording in the app, diagram and write-ups.
- *Market benchmark:* what comparable resale flats sold for (median, range, n, confidence). Not a predicted "true value" and not a prediction of the BTO's selling price.
- *Household fit:* affordability, waiting time and region for one household. Must-haves (affordable, within the time limit, minimum lease) rank first; a weighted score orders the rest.
- *Assumed BTO price:* benchmark less 30% (user-provided).
- **Not built (future work):** value at MOP from similar-age flats; the "wait for the next launch" option. Do not describe either as a feature.
- **Flag:** `notes_human/existing_tools.md` (the user's own note; I may not edit it) lists "value an upcoming BTO before prices are published" and "estimate value at MOP from similar-age flats" as things no HDB tool does. The first is only partly true of this tool, the second is not built. The presentation should not claim them as features.

## Stage status (CLAUDE.md workflow, hard stop between stages)
| Stage | Status |
|---|---|
| 1 Ingest and clean | Built, confirmed by user |
| 2 Comparables (street-first, then widening ladder) | Built, confirmed |
| 3 Benchmark (all-leases and lease-matched side by side) | Built, confirmed |
| 4 Household economics | Built, confirmed |
| 5 Scoring | Built, confirmed |
| 6 Sensitivity | Built, confirmed |
| 7 UI (Streamlit) | Built; user reviewed and asked for five fixes, all done. Not formally re-confirmed after the fixes |
| 8 Agent orchestration | Built, run live 2026-11-07 (P1 and P2, total spend $0.0068). **Confirmed by user 2026-11-09** (button and price checks still open) |
| 9 Guardrails | **Built 2026-11-09; confirmed by user 2026-11-09.** `src/guardrails.py`: number-fidelity check (flags figures no tool returned; catches the live "$30,821"), refusal when no option has a price, flag when no tool was called, tightened prompt. 87 tests pass. Live re-run P2 2026-11-09: status ok, no invented figure, claims hand-checked correct, total spend $0.0109 |
| 10 Evaluation | **Built and run 2026-11-09; confirmed by user 2026-11-09.** `src/evaluate.py`, `config/evaluation.yaml`, report `evaluation_report.md`, interpretation `evaluation_findings.md` (read its caveats). 3 models x 2 personas x 3 conditions x 5 runs; spend so far $0.54. Not done: free-text box, adversarial questions, human grading of reasons |

124 tests pass on the map branch (`.venv/bin/python -m pytest tests -q`). Everything is committed locally; see `git log`. Total LLM spend to date $0.54 of the $2 ceiling.

## How the prototype was built (five sessions)
Session 5 (2026-11-14 to 15): Fable planning and critique, discount backtest over seven launches, calibrated discount in the tool, new model rules and inputs, stress test, two rounds of UI review and a redesign.
Session 4 (2026-11-07 to 14): stage 8 live run and confirmation, stage 9 guardrails, stage 10 evaluation (three models), failure log, discount validation against HDB's Nov 2026 prices, Fable planning prompt.
Recorded at the user's request; the reasons are the user's account. Session 1 (2026-10-20): planning, interview, research, proposal. Session 2 (2026-10-20 to 21): stages 1 to 3 and grant verification. Session 3 (2026-10-21 to 22): BTO table, personas, street matching, stages 4 to 8, diagram, framing. Reasons for three sessions: a context-limit failure when the resale CSV was loaded into the chat (so data is handled in code, never pasted), and decision points needing the user (lease filter, neighbour towns, grant figures, personas). This file and CLAUDE.md are what let each new session resume.

## Key decisions and assumptions (all in config files, each with a status)
- **BTO price = lease-matched benchmark x (1 - 0.38)** since 2026-11-14 (backtest, band 0.33 to 0.41; see START HERE). Before that: 0.30, user-provided (`config/assumptions.yaml` `bto_price_discount`). P1's BTO recommendation holds down to about an 8% discount. **Checked 2026-11-09 against HDB's published Nov 2026 prices** (`discount_validation.md`): the model's 4-room estimates sit inside every published range for both towns; the real discount against the model's benchmark is about 31% to 36%, so 30% is slightly conservative. One launch only.
- **BTO build time 42 months from launch** (user-provided), used only when `est_completion` is blank; since 2026-11-14 both projects carry HDB's annex estimate (BDK01 2030-01, SBW01 2029-09).
- **Loan model:** grants count toward the down payment; loan = least of 75% LTV, price minus grants, and the 30%-of-income repayment cap; savings cover the rest; 25-year tenure (personas have no ages).
- **Floor areas (assumed, not HDB figures):** 2 ROOM 41, 3 ROOM 65, 4 ROOM 93, 5 ROOM 110 sqm.
- **Scoring defaults (proposed, adjustable):** weights affordability 0.4, waiting 0.3, region 0.3 (normalised); waiting score 0 at 60 months; region 1 / 0.5 neighbour / 0. `config/scoring.yaml`.
- **Personas (illustrative, chosen to show two typical situations, not representative households):** P1 Long-term BTO buyer (Sembawang, minimum lease **95** years), P2 Budget-focused resale buyer (Bedok, no minimum). Both: $6,000 income, $80,000 savings, 4 ROOM, no time pressure. The original four and two earlier drafts are future work.
- **P1 minimum lease, honest record:** at the realistic 80 years, the older Sembawang resale row ranks first (0.617 vs BTO 0.518), because the lease check uses each row's *median* lease (90.4 years) and that flat is affordable. 95 was chosen on 2026-10-21 after seeing this, to make the BTO the recommendation. Do not describe it as a value chosen blind. At 80 the tool legitimately says resale fits P1 better; the user asked that this be recorded openly.
- **"Buy resale now" is a benchmark, not a flat:** the preferred town, the persona's flat type, the BTO's assumed floor area, no street filter, shown twice (lease > 80 years; all leases). It always sits in the preferred town, so it always scores 1.0 on region (a tilt toward resale). The persona's minimum lease filters options but never changes which comparables are chosen.
- Street-level matching: `bto_projects.csv` `nearby_streets`: BDK01 = BEDOK STH RD; UPPER EAST COAST RD (the latter has zero resale rows; Bayshore streets also zero), SBW01 = ADMIRALTY DR; ADMIRALTY LINK. Street step needs >= 30 sales else the town ladder runs.

## Results at defaults (see `agent_generated/outputs/sensitivity_report.md`)
At discount 0.38 (2026-11-14): P1 recommends the Sembawang BTO (0.511), robust to build time, rate, lease threshold and weights; flips if the discount < 20%, savings < ~$55K, or minimum lease <= 90. P2 recommends older Bedok resale; flips to the Sembawang BTO if the loan rate > ~3.4% or the affordability weight > ~0.88.

## Open threads (what needs the user)
1. **Fable follow-up plan:** being executed; see START HERE.
2. **Decisions from the discount validation:** (a) project mapping confirmed 2026-11-14; (b) whether to show HDB's published price ranges for these projects beside the tool's estimate (changes the framing; unanswered); (c) backtest of earlier launches done 2026-11-14.
3. **Push to GitHub.** Claude commits locally only. `origin` (https://github.com/fzulkifli/GLBL-5053-Term-Project, private) is many commits behind. Run `git push`. Never commit `.env`.
4. **Presentation:** not started (on hold at the user's request); a deliverable. Use the failure log, evaluation findings, backtest report and stress test.
5. **Small open checks:** the web app's "Explain this result" button with a key (not reported back); stage 7 not formally re-confirmed after its fixes.
6. **Decision offered, unanswered:** make the resale option's town selectable, or add a resale row in each BTO's own town, to remove the region bias toward resale.
7. **Fix `notes_human/existing_tools.md` claims** (see framing section). Only the user may edit it, or ask me to append a labelled correction.
8. **Remaining grant/loan uncertainties** (details in `grant_verification.md`): ceiling revision dates user-provided; extended-family $24,000 ceiling unverified; lower ceiling for short-lease/2-room Flexi; singles figures conflict; 2.6% loan rate moves quarterly. `proposal.md`, `workflow.md` not reviewed in full.
9. CLAUDE.md still says "BTO project data is hand-entered (5 to 8 projects)"; there are 2 projects (6 rows). Asked whether to fix; unanswered.

## Decisions closed 2026-11-28 (user)
- **Feature freeze** after one last feature: the 3D map as a tab in the app. Then: (1) Remotion demo video, (2) code clean-up and a step-by-step README, (3) HTML class presentation, (4) final showcase report and debrief.
- **Map branch committed and merged** into `main` (`51adf82`). The 174 MB Master Plan file is gitignored; download steps and SHA-256 in `config/map3d.yaml`.
- **Bayshore Oasis plot:** stays unconfirmed (the user found no public site plan); state it as a limitation.
- **Lease-length adjustment and commute time:** explored, not adopted, because of complexity. Wording agreed with care: commute is partly reflected in town-level resale prices; lease is handled by the > 80-year filter rather than captured implicitly (see `analysis/benchmark_location_observation.md`).
- **Answered 2026-11-28:** amenities FAQ wording approved and added to the app; HDB's published Nov 2026 ranges stay out of the app, and the presentation quotes the leave-one-launch-out result instead (6 of 6 inside, mean abs error 7.4%), noting Nov 2026 is in the calibration set; the user's pre-session-6 edits committed (`bdec464`).
- **Last feature done and confirmed by the user (stage 7 checked, 2026-11-28):** "3D map" tab in `app.py` (`8695457`). Features are frozen.
- **Code clean-up done (2026-11-28, user-approved after a side-by-side test):** removed `src/ingest.py` and `map_preview.py`, unused imports and one unused parameter; pinned `requirements.txt` (Python 3.12.1; added `altair`, `pydeck`). Baseline and cleaned copies gave identical outputs; the cleaned copy ran from a fresh venv. 
- **README written (2026-11-28)** and verified in a fresh clone. 
- **Node.js v26.13.1 / npm 11.20.0 installed by the user (2026-11-28, official macOS installer, /usr/local/bin).** Remotion plugin `remotion@remotion` installed (user scope); start a new session so it loads. Next: Remotion demo video from real app screenshots (no mocked numbers; credit line), then HTML presentation, final report.

## Next steps
0. **3D map (session 6):** user to decide integration (for example a tab or expander in the app, or presentation visuals only), then commit and merge `feature/bayshore-3d-map`. Copy the raw files first (START HERE). The map's coordinates could also support item 7.
1. Presentation (follow-up step 7; on hold until the user says), with a limitations slide drawn from `failure_log.md`, `evaluation_findings.md`, `backtest_report.md` and `stress_test_2026-11.md`. Then step 8: wrap-up and `git push`.
2. Update `agent_generated/diagrams/tool_overview.svg` and `.png` to show stages 9 and 10, the backtest and the new app layout.
3. Update `progress_log.md` and `failure_log.md` only when the user asks.

4. **Decide: FAQ entry on why amenities are not scored** (offered 2026-11-15; ~5 min). Suggested wording: the resale option is a town-wide benchmark, not one flat, so distances to amenities cannot be measured fairly for it; prices already carry part of a town's amenity value.
5. **Decide: street price vs town calibration for Bayshore Oasis** (raised 2026-11-15). The 0.38 discount was calibrated on town-ladder prices, but the live Bedok BTO is priced from the street step ($985,444 vs town $928,000), so its estimate is probably a little high relative to the calibration. Options: (1) state it in the FAQ and failure log (recommended now, ~5 min); (2) price live BTO rows on the town ladder too (Bedok BTO about $575,000; P1/P2 results unchanged; drops the user-reviewed street step for BTO rows); (3) street lists for all 54 backtest projects (several hours). Sembawang is unaffected (falls back to the town).

### Later, by the user (added 2026-11-15 at the user's request; not started)
6. **Lease-length model.** Estimate how remaining lease generally affects resale price, so the benchmark could be lease-adjusted instead of only filtered (today: two medians, 80+ years vs all leases, no adjustment inside each set; the 80+ comparables have a median of about 85 to 93 years, not 99, so part of the measured BTO discount pays for extra lease). Options discussed 2026-11-15: lease bands (60-79, 80-89, 90+; about 1 h, thinner samples) or a regression of price on remaining lease per town and flat type (about half a day; compare with Bala's table). Use `data/processed/resales_full.csv`; keep it a separate, deterministic step; re-run the backtest if the benchmark changes.
7. **Commute time to the CBD or a town centre: decide whether to model it.** Not modelled today (optional criterion in CLAUDE.md). The issue raised 2026-11-15: the resale option is a town-wide benchmark, not one flat, so a distance can only be measured fairly per town (for example town centroid to Raffles Place via OneMap routing) or with geocoded comparables. Geocoding breaks the town-level, no-geocoding decision of 2026-10-20, so decide that first. Related: amenities are not scored for the same reason (display-only list for the BTO projects offered, needs the Nov 2026 launch page), and geocoded comparables within 1 to 2 km of each site would also address F23.

## Stage 9 and 10 key results (details in the files named)
- Guardrails (`src/guardrails.py`): number-fidelity check, sparse-data refusal, no-tool-call flag, tightened prompt. The live re-run on P2 had no invented figure.
- Evaluation (`evaluation_findings.md`): a plain LLM named an option failing the must-haves in 30% to 100% of runs; the tool agent named the tool's top option in 60 of 60 runs with all figures grounded, for all three models. **Caveat:** the guardrail never fired in 30 guarded runs, so the evaluation does not show the stage 9 prompt or check doing work (failure log F19).
- Failure log (`failure_log.md`): F1 to F20 plus assumptions A1 to A5. Living document.

## Known issues and unverified assumptions
1. Ladder windows, area tolerances and `min_comparables: 30` are proposed defaults (ladder, 30 and keeping duplicates were confirmed by the user 2026-10-21). Neighbours: two per town chosen by closest median price per sqm from an unverified geographic candidate pool; some picks are weak fits.
2. Tengah has no resale history; benchmarked via Choa Chu Kang and Jurong West (low confidence).
3. The 80-year lease-matched threshold is arbitrary. The benchmark does not control for flat model (`BenchmarkPair.note`). Wide ranges in mixed old/new towns accepted for now; if results are too vague, revisit the threshold, area tolerance, or split by lease band or flat model.
4. The lease must-have uses the row's median remaining lease, not each flat's. A per-flat filter would be a model change.
5. The two benchmarks can sit on different ladder steps or towns; always show each one's step and confidence.
6. Validation limits in `clean.py` (area 20 to 400 sqm, lease <= 99 years) are my choices; they excluded nothing. 79 exact-duplicate rows are flagged and kept.
7. The resale data came from a manual download (the API ingest script never worked and was removed 2026-11-28). Do not refetch.
8. Sensitivity changes one assumption at a time (weights rescale the other two proportionally); joint changes are not explored.

## Future work (not implemented)
- **DCF-based affordability (user's idea, deferred 2026-11-07 until stages 9 and 10 are done).** Rework the 0-to-1 affordability *score* as a discounted-cash-flow measure, for example the present value of total housing cost over the loan horizon as a share of the present value of income. Keep HDB's rules (upfront cash, 30% repayment cap) as must-haves. It would put the BTO wait into dollars (rent paid while waiting) instead of only the linear waiting score. Caveat: with flat income and the discount rate equal to the loan rate, the mortgage's present value equals the loan, so the gain comes only from timing, rent, a different discount rate or income growth, all assumptions. Open inputs: income growth (flat or a rate), rent during the wait (needs a monthly current housing cost per persona), discount rate, horizon. Plan: build as a switchable alternative beside the current method, then regenerate the sensitivity report, tests and diagram. The current `max_loan()` in `src/household.py` is already a present value of capped payments.
- **Free-text question box in the web app (user decision 2026-11-09: after stage 10).** The app's "Explain this result" button sends one fixed question (`app.py` line ~120). The CLI (`python -m src.agent --question`) already takes free text. Add `st.text_input` once guardrails (stage 9) and evaluation (stage 10) exist, since free text is where off-topic or number-inventing questions arrive.
Two more personas; more BTO projects (add rows to the CSV); coordinate-based matching (OneMap); control for flat model in the benchmark; value at MOP; "wait for the next launch"; a per-flat lease filter; critic agent (stretch).

## Where things are
- 3D map (branch `feature/bayshore-3d-map`, uncommitted): `src/map3d.py`, `config/map3d.yaml`, `tests/test_map3d.py`, `data/processed/map3d/`, renders in `agent_generated/outputs/map3d/`.
- Code: `src/` (`clean.py`, `comparables.py`, `benchmark.py`, `household.py`, `scoring.py`, `sensitivity.py`, `llm.py`, `agent.py`, `guardrails.py`, `evaluate.py`, `map3d.py`), `app.py`, tests in `tests/`.
- Config: `config/` (`comparables.yaml`, `assumptions.yaml`, `scoring.yaml`, `personas.yaml`, `llm.yaml`, `evaluation.yaml`).
- Data: `raw_materials/` (frozen, read-only, hashes in PROVENANCE.md), `data/processed/resales.csv` (78,158 rows), `logs/provenance.jsonl`. `data/llm_cache/` and `logs/llm_usage.jsonl` hold all live LLM responses and spend. `raw_materials/hdb_nov2026_bto_annex_a.pdf` is HDB's Nov 2026 price annex.
- Notes and outputs: `agent_generated/`, split into subfolders on 2026-11-14: `planning/` (proposal, workflow, research notes, `fable_prompt.md`, `fable_plan.md`), `curated_data/` (`bto_projects.csv` and review notes, Nov 2026 price transcription; backtest CSVs go here), `analysis/` (discount validation, grant verification, evaluation findings), `records/` (failure log, progress log), `outputs/` (script-written reports: cleaning, sensitivity, evaluation), `diagrams/`, `archive/` (old dated handovers). This file stays at the top.
- Commands: see CLAUDE.md. App: `.venv/bin/streamlit run app.py` (local only, http://localhost:8501).
- `pypdf` is NOT in `.venv` (import fails). The HDB annex PDF was read with a throwaway venv in the session scratchpad. Install it in a scratch venv again if more annexes need reading, or ask the user before adding it to `.venv`.

## Conventions to keep
- Never edit `notes_human/`. Raw files in `raw_materials/` are add-only. Agent output goes to `agent_generated/` with a provenance header. User reviews live in `review/` as `<name>_review.md` with [bracketed] comments. Update PROVENANCE.md with every file added, moved or derived.
- Do not tune assumptions to produce a desired result; report why and propose a realistic change instead.
- Explain SHA-256 and other jargon briefly; the user is new to some of this.
- Overwrite this file at the end of each session; do not create dated copies.
