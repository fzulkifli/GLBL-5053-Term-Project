# Handover: current state

> **Provenance:** AI-generated (Claude Code). Last updated 2026-11-15 (end of session 5). Overwritten at the end of every session, so it always reflects now. Derives from the work in this repo; older snapshots are in `archive/`. Read this, then [../CLAUDE.md](../CLAUDE.md) and [../PROVENANCE.md](../PROVENANCE.md).

## START HERE: status at the end of session 5 (2026-11-14 to 15)
**Plan being executed:** `agent_generated/planning/fable_followup.md` (Claude Fable 5.1). Steps 0 to 6 are done. **Step 7 (presentation) is on hold until the user says**; step 8 (wrap-up, `git push`) follows it. Everything is committed locally; 113 tests pass; GitHub `origin` is many commits behind (not pushed).

**What changed in session 5 (details in `records/progress_log.md`, `records/failure_log.md` F21 to F31):**
- **Backtest** (`src/backtest.py`, `outputs/backtest_report.md`): seven HDB launches, leave-one-launch-out. Standard 4-room discount median 37.6% (IQR 32.9% to 41.0%, n 26); 47 of 54 inside HDB's range (old 30%: 38 of 54). Plus/Prime were not discounted more than Standard (F23). The backtest uses the town ladder only: no `nearby_streets` exist for the six earlier launches.
- **Discount in the tool:** 0.38 with band 0.33 to 0.41 (`assumptions.yaml`, user decision: one number plus band; class, trend and town effects stated as limitations).
- **Model additions:** income-ceiling must-have ($16,000); HDB's 5% rule when EHG > 95% of price (BTO); CPF lease warning (flag only, rule user-confirmed); Proximity Housing Grant (self-declared, preferred-town resale only); fifth option "resale elsewhere, closest price to the BTO" (no town is near the BTO price: gap shown; the app suggests a property agent for budget searches).
- **Live projects:** BDK01 = Bayshore Oasis (Plus), SBW01 = Sembawang Anchor (Standard), user-confirmed; HDB annex waiting times 38 and 34 months. Sembawang BTO estimate $403,000 (inside HDB's range). Recommendations unchanged: P1 Sembawang BTO (0.551), P2 older Bedok resale.
- **App redesigned** after two user reviews: header with annex and Flat Portal links; "How it works" (four steps + More: launch, FAQ, sensitivity); recommendation card (four metrics + AI explain button); two large tabs (Compare options with "What's next?" links; Details); sidebar groups; theme in `.streamlit/config.toml`; presets confirmed "for now".
- **Stress test** (`scripts/stress_test.py`, `analysis/stress_test_2026-11.md`): 13 pass, 2 partial, 2 fixed.

**Waiting on the user:**
1. Save the Nov 2026 launch page (recovery rates for Bayshore Sails, Bayshore Oasis, Merpati Meadow, Toa Payoh Hillside; also amenity details for an optional display-only list).
2. Say when to start the presentation (step 7).
3. The two open decisions in Next steps (items 4 and 5); items 6 and 7 are the user's own later work.

**Session practice:** credits are limited; update this section after every step. Update `progress_log.md` and `failure_log.md` only when the user asks.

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

87 tests pass (`.venv/bin/python -m pytest tests -q`). Everything is committed locally; see `git log`. Total LLM spend to date $0.54 of the $2 ceiling.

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

## Next steps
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
7. `src/ingest.py` (API bulk download) never completed a valid run; the data came from a manual download. Do not refetch.
8. Sensitivity changes one assumption at a time (weights rescale the other two proportionally); joint changes are not explored.

## Future work (not implemented)
- **DCF-based affordability (user's idea, deferred 2026-11-07 until stages 9 and 10 are done).** Rework the 0-to-1 affordability *score* as a discounted-cash-flow measure, for example the present value of total housing cost over the loan horizon as a share of the present value of income. Keep HDB's rules (upfront cash, 30% repayment cap) as must-haves. It would put the BTO wait into dollars (rent paid while waiting) instead of only the linear waiting score. Caveat: with flat income and the discount rate equal to the loan rate, the mortgage's present value equals the loan, so the gain comes only from timing, rent, a different discount rate or income growth, all assumptions. Open inputs: income growth (flat or a rate), rent during the wait (needs a monthly current housing cost per persona), discount rate, horizon. Plan: build as a switchable alternative beside the current method, then regenerate the sensitivity report, tests and diagram. The current `max_loan()` in `src/household.py` is already a present value of capped payments.
- **Free-text question box in the web app (user decision 2026-11-09: after stage 10).** The app's "Explain this result" button sends one fixed question (`app.py` line ~120). The CLI (`python -m src.agent --question`) already takes free text. Add `st.text_input` once guardrails (stage 9) and evaluation (stage 10) exist, since free text is where off-topic or number-inventing questions arrive.
Two more personas; more BTO projects (add rows to the CSV); coordinate-based matching (OneMap); control for flat model in the benchmark; value at MOP; "wait for the next launch"; a per-flat lease filter; critic agent (stretch).

## Where things are
- Code: `src/` (`clean.py`, `comparables.py`, `benchmark.py`, `household.py`, `scoring.py`, `sensitivity.py`, `llm.py`, `agent.py`, `guardrails.py`, `evaluate.py`; `ingest.py` unused), `app.py`, tests in `tests/`.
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
