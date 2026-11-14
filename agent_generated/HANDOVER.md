# Handover: current state

> **Provenance:** AI-generated (Claude Code). Last updated 2026-11-14 (end of session 4). Overwritten at the end of every session, so it always reflects now. Derives from the work in this repo; `handover_2026-10-20.md` and `handover_2026-10-21.md` are older snapshots kept for history. Read this, then [../CLAUDE.md](../CLAUDE.md) and [../PROVENANCE.md](../PROVENANCE.md).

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

## How the prototype was built (four sessions)
Session 4 (2026-11-07 to 14): stage 8 live run and confirmation, stage 9 guardrails, stage 10 evaluation (three models), failure log, discount validation against HDB's Nov 2026 prices, Fable planning prompt.
Recorded at the user's request; the reasons are the user's account. Session 1 (2026-10-20): planning, interview, research, proposal. Session 2 (2026-10-20 to 21): stages 1 to 3 and grant verification. Session 3 (2026-10-21 to 22): BTO table, personas, street matching, stages 4 to 8, diagram, framing. Reasons for three sessions: a context-limit failure when the resale CSV was loaded into the chat (so data is handled in code, never pasted), and decision points needing the user (lease filter, neighbour towns, grant figures, personas). This file and CLAUDE.md are what let each new session resume.

## Key decisions and assumptions (all in config files, each with a status)
- **BTO price = lease-matched benchmark x (1 - 0.30).** 30% is user-provided (`config/assumptions.yaml` `bto_price_discount`). P1's BTO recommendation holds down to about an 8% discount. **Checked 2026-11-09 against HDB's published Nov 2026 prices** (`discount_validation.md`): the model's 4-room estimates sit inside every published range for both towns; the real discount against the model's benchmark is about 31% to 36%, so 30% is slightly conservative. One launch only.
- **BTO build time 42 months from launch** (user-provided), so est. completion 2030-05 for every row. `est_completion` is blank in the CSV (HDB has not published it).
- **Loan model:** grants count toward the down payment; loan = least of 75% LTV, price minus grants, and the 30%-of-income repayment cap; savings cover the rest; 25-year tenure (personas have no ages).
- **Floor areas (assumed, not HDB figures):** 2 ROOM 41, 3 ROOM 65, 4 ROOM 93, 5 ROOM 110 sqm.
- **Scoring defaults (proposed, adjustable):** weights affordability 0.4, waiting 0.3, region 0.3 (normalised); waiting score 0 at 60 months; region 1 / 0.5 neighbour / 0. `config/scoring.yaml`.
- **Personas (illustrative, chosen to show two typical situations, not representative households):** P1 Long-term BTO buyer (Sembawang, minimum lease **95** years), P2 Budget-focused resale buyer (Bedok, no minimum). Both: $6,000 income, $80,000 savings, 4 ROOM, no time pressure. The original four and two earlier drafts are future work.
- **P1 minimum lease, honest record:** at the realistic 80 years, the older Sembawang resale row ranks first (0.617 vs BTO 0.518), because the lease check uses each row's *median* lease (90.4 years) and that flat is affordable. 95 was chosen on 2026-10-21 after seeing this, to make the BTO the recommendation. Do not describe it as a value chosen blind. At 80 the tool legitimately says resale fits P1 better; the user asked that this be recorded openly.
- **"Buy resale now" is a benchmark, not a flat:** the preferred town, the persona's flat type, the BTO's assumed floor area, no street filter, shown twice (lease > 80 years; all leases). It always sits in the preferred town, so it always scores 1.0 on region (a tilt toward resale). The persona's minimum lease filters options but never changes which comparables are chosen.
- Street-level matching: `bto_projects.csv` `nearby_streets`: BDK01 = BEDOK STH RD; UPPER EAST COAST RD (the latter has zero resale rows; Bayshore streets also zero), SBW01 = ADMIRALTY DR; ADMIRALTY LINK. Street step needs >= 30 sales else the town ladder runs.

## Results at defaults (see `agent_generated/outputs/sensitivity_report.md`)
P1 recommends the Sembawang BTO (0.52), robust to build time, rate, lease threshold and weights; flips if the discount < ~8%, savings < ~$50K, or minimum lease <= 90. P2 recommends older Bedok resale (0.68); flips to the Sembawang BTO only if the loan rate > ~3.4% or the affordability weight > ~0.87.

## Session 5 (2026-11-14) changes, read before the sections above
- Fable plan written (`fable_plan.md`). Executing it step by step. Step 0 (register) and step 1 (`as_of` on `select_comparables` and `benchmark`, 4 leakage tests) done.
- **User decision 2026-11-14: `street_step.months` 36 -> 12.** Sembawang BTO now uses the town "tight" step: benchmark $650,000, estimate $455,000 (was $395,500), confidence high. Bedok unchanged. Rankings unchanged for P1 and P2. New flip points: P1 discount 19% to 20% (was 7% to 8%), P1 savings $60K to $65K, rate 4.4% to 4.5%; P2's affordability-weight flip is gone. The 30% now sits above HDB's Sembawang ranges (failure log F21; `discount_validation.md` banner). Figures elsewhere in this file and in `evaluation_findings.md` predate this change. Four test fixtures were updated to the new figures.
- Plan step 2 done: `src/clean.py` takes `--window-months` and `--tag`; `data/processed/resales_full.csv` holds all 243,176 sales (2017-01 to 2026-10) for the backtest. The frozen `resales.csv` is unchanged (hash re-checked) and is still what the tool uses. 93 tests pass.
- Plan step 3 done: price annexes for five past launches saved unmodified in `raw_materials/hdb_bto_annexes/` and registered (Oct 2024 [prices in Annex B], Feb 2025, Jul 2025, Oct 2025, Jun 2026). Feb 2026 failed by script (HTTP 404); the user downloaded it by hand and it is saved and registered too. With Nov 2026 that is seven launches. The user saved HDB's launch press-release pages for Oct 2024 to Jun 2026 (`raw_materials/hdb_bto_launch_pages/`); Plus/Prime subsidy recovery rates transcribed to `agent_generated/curated_data/hdb_subsidy_recovery_rates.csv` (Plus 6% to 8%, Prime 9% to 14%). Nov 2026 page not saved yet, so the Bayshore and Merpati rates are missing. `pypdf` is in a scratch venv only, not `.venv`.
- Next: plan step 4 (transcribe the annexes to `agent_generated/curated_data/hdb_bto_launch_prices.csv`, with a transcription check and a user spot-check), then step 5 (backtest).

## Open threads (what needs the user)
1. **Fable planning session (next step, user's plan 2026-11-14).** The user has Claude Fable credits expiring around 2026-11-17. Prompt saved in `agent_generated/planning/fable_prompt.md` (run in a fresh session). Fable is to write `agent_generated/planning/fable_plan.md`: a backtest design to replace the 30% with an empirical discount from past launches, a critic review, and a slide storyline. Then a cheaper model carries out the plan step by step. If `fable_plan.md` exists, read it before doing anything else.
2. **Decisions from the discount validation (unanswered):** (a) confirm the project mapping inferred from unit counts: BDK01 = Bayshore Oasis (Plus, 38 months), SBW01 = Sembawang Anchor (Standard, 34 months); if confirmed, fill `classification` and waiting time in `bto_projects.csv`; (b) whether to switch to HDB's published price ranges for these projects, which changes the framing; (c) whether to backtest earlier launches (now the planned Fable task).
3. **Push to GitHub.** Claude commits locally only. `origin` (https://github.com/fzulkifli/GLBL-5053-Term-Project, private) is many commits behind. Run `git push`. Never commit `.env`.
4. **Presentation:** not started; a deliverable. Use the failure log, evaluation findings and discount validation.
5. **Small open checks:** the web app's "Explain this result" button with a key (not reported back); stage 7 not formally re-confirmed after its fixes.
6. **Decision offered, unanswered:** make the resale option's town selectable, or add a resale row in each BTO's own town, to remove the region bias toward resale.
7. **Fix `notes_human/existing_tools.md` claims** (see framing section). Only the user may edit it, or ask me to append a labelled correction.
8. **Remaining grant/loan uncertainties** (details in `grant_verification.md`): ceiling revision dates user-provided; extended-family $24,000 ceiling unverified; lower ceiling for short-lease/2-room Flexi; singles figures conflict; 2.6% loan rate moves quarterly. `proposal.md`, `workflow.md` not reviewed in full.
9. CLAUDE.md still says "BTO project data is hand-entered (5 to 8 projects)"; there are 2 projects (6 rows). Asked whether to fix; unanswered.

## Next steps
1. Run the Fable planning prompt; then carry out `fable_plan.md` one step at a time (backtest first).
2. Presentation, with a limitations slide drawn from `failure_log.md` and `evaluation_findings.md`.
3. Update `agent_generated/diagrams/tool_overview.svg` and `.png` to show stages 9 and 10.
4. Update `progress_log.md` for the professor at each milestone.
5. Keep adding to `failure_log.md` whenever something breaks or a limit is found.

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
