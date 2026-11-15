# Handover: current state

> **Provenance:** AI-generated (Claude Code). Last updated 2026-11-14 (session 5, after follow-up plan step 6). Overwritten at the end of every session, so it always reflects now. Derives from the work in this repo; `handover_2026-10-20.md` and `handover_2026-10-21.md` are older snapshots kept for history. Read this, then [../CLAUDE.md](../CLAUDE.md) and [../PROVENANCE.md](../PROVENANCE.md).

## START HERE: session 5 status (2026-11-14). Read this before anything below
**The plan being executed is `agent_generated/planning/fable_followup.md`** (written by Claude Fable 5.1; it supersedes the step order in `fable_plan.md`). Do one step at a time and stop at every "STOP: ask the user".

Done this session (all committed locally, 112 tests pass):
- `fable_plan.md` steps 0 to 3: `as_of` on `select_comparables`/`benchmark` with leakage tests; `data/processed/resales_full.csv` (all 243,176 sales 2017-01 to 2026-10, for the backtest only; the frozen 36-month file is unchanged and still the tool's dataset); seven launch annexes saved in `raw_materials/hdb_bto_annexes/` plus the Nov 2026 annex.
- **User decision: `street_step.months` 36 -> 12.** Sembawang BTO estimate $395,500 -> $455,000 (town "tight" step, $650,000 benchmark); above HDB's Sembawang Anchor range; rankings unchanged; P1 discount flip now 19%-20% (F21). Figures elsewhere in this file and in `evaluation_findings.md` predate this.
- HDB launch press-release pages (Oct 2024 to Jun 2026) saved by the user in `raw_materials/hdb_bto_launch_pages/`; Plus/Prime subsidy recovery rates in `curated_data/hdb_subsidy_recovery_rates.csv` (Plus 6-8%, Prime 9-14%). Per the Fable follow-up, rates are a displayed restriction and an explanatory check, never a price adjustment.
- `agent_generated/` split into subfolders (planning, curated_data, analysis, records, outputs, diagrams, archive).
- **Follow-up step 0 and step 1 done:** `curated_data/hdb_bto_launch_prices.csv`, 229 rows over 7 launches (2-room Flexi, 3-, 4-, 5-room and 3Gen; 58 four-room: 27 Standard, 16 Plus, 15 Prime), parsed by script (`scripts/annex/`); 220 of 229 price ranges cross-checked against HDB's comparables tables (the other 9 are 3Gen and a balcony variant, which HDB lists once). Deliberately not transcribed: HDB's illustrative 'price including grants', CCAs, short-lease Flexi tables. Nov 2026 re-transcribed: Toa Payoh Hillside (Prime) added; three town errors fixed (Plantation Dew = Tengah, Chencharu Acres = Yishun, Merpati Meadow = Geylang; F22). Check file: `analysis/backtest_transcription_check.md`.

- **Follow-up step 2 done (backtest):** `src/backtest.py` (`python -m src.backtest`, 8 s, no LLM), 9 tests, outputs `outputs/backtest_results.csv` and `outputs/backtest_report.md`. User accepted leave-one-launch-out as primary and passed the transcription spot-check. Results (54 headline 4-room rows, 7 launches): Standard median d_mid **37.6%** (IQR 32.9% to 41.0%, n 26), Plus 35.3% (n 16), Prime 32.6% (n 12); 20 of 26 Standard rows above 30%. Leave-one-out per-class: 47 of 54 inside HDB's range, mean abs error 7.0%; one pooled number 48 of 54, 7.3%; fixed 30% (today) 38 of 54, 10.2%. Acceptance: Sembawang Anchor d_mid 0.4308 (exact). **Falsifiers:** Standard trend +1.0 pt per launch (town mix confounds it); Plus/Prime NOT larger than Standard, so Fable's planned sentence is unsupported (F23); 12-month variant untestable (53 of 54 rows already on the 12-month step); region spread (28% to 39%) larger than class spread (33% to 38%), confounded.

**Step 3 decided by the user (2026-11-14): one number plus a band**, no per-class/trend/town split (stated as limitations in `outputs/backtest_report.md`, Decision section, and in the app's "Limits" list).

- **Follow-up step 4 done (2026-11-14):** `assumptions.yaml` `bto_price_discount` = **0.38** (status backtest, previous 0.30, band [0.33, 0.41], n 26, seven launches, source the backtest report). BTO rows carry `price_band` (benchmark x (1 - 0.41) to x (1 - 0.33)). App: the discount is shown read-only in the sidebar ("calibrated on 7 launches") with the override slider and build time under "Advanced"; new "Price band" column; "Price basis" names the step and window (e.g. "town, last 12 months"); "The only option that meets your must-haves" wording when one passes; limits list states the discount limitations. Agent tool output adds the price band and calibrated band (so the guardrail treats them as grounded). Sensitivity report regenerated with the band shown; flips inside the band would be flagged (none are). Skipped: per-class lookup (user chose none); Plus/Prime restriction note (needs `classification` in `bto_projects.csv`, blocked on the mapping confirmation).
- **Effects at defaults:** rankings unchanged (P1 Sembawang BTO 0.511, P2 older Bedok resale). Sembawang BTO estimate $455,000 -> **$403,000** (band $383,500 to $435,500), now inside HDB's Sembawang Anchor range ($312k to $428k); P1 cash needed $50,750. Flip changes: P1 rate flip gone (was 4.4%); P1 savings flip $60-65K -> $50-55K; P2 now flips to Sembawang BTO at affordability weight 0.88; P2's 4.4% rate flip gone. Discount flips (P1 19%-20%) are far below the band. Stage 10 evaluation figures predate this (old prices); not re-run.
- **User decision 2026-11-14: hold step 7 (presentation) for now.** Goal for the session end: an updated tool to test in the UI (`.venv/bin/streamlit run app.py`).

- **Follow-up step 5 done (2026-11-14):** app sidebar: flat-size selectbox (2-room Flexi to 5-room; persona gives the default); income up to $25,000; wait and lease as plain choices with a "Custom" number; "What matters most?" presets (`config/scoring.yaml` `presets`, PROPOSED Fable weights, user has not confirmed them) with sliders under "Advanced: adjust weights"; citizen/first-timer assumption stated; plain-English renames in the app only ("including older flats", "80+ years of lease left", "typical recent resale price"; the agent still uses internal names). Model: new must-have `eligible_ok` (income above $16,000: BTO "not eligible for a new flat", resale "bank loan needed, not modelled"); 95% EHG rule for BTO (`assumptions.yaml` `min_own_payment_when_ehg_high`, verified, quoted from HDB launch pages 2024-10 to 2026-02): EHG > 95% of price means no loan and 5% from savings; upfront never negative. **CPF lease warning added 2026-11-14 (user confirmed the rule and chose a flag only):** `assumptions.yaml` `cpf_lease_coverage` (cover to age 95, status user-confirmed, no official page saved yet); app input "Age of the youngest buyer" (default 30, an assumption); rows with lease < 95 - age get a "CPF warning" column entry, a warning in the details and a limits line; economics unchanged (cash needed understated on flagged rows). P2's older Bedok resale (lease ~59) is flagged at age 30. Agent output carries `cpf_lease_warning`; personas.yaml has no ages, so the CLI never flags.
- **Follow-up step 6 done (2026-11-14):** `scripts/stress_test.py` (`.venv/bin/python -m scripts.stress_test`) and `analysis/stress_test_2026-11.md`. 13 pass, 2 partial (S2 no CPF lease warning, since added; S8 no note that the only passing option is in another town), 2 defects fixed (S7 Tengah missing from the app's town list; S14 price-band column label). Open cosmetic: "Cash needed" not labelled as break-even savings; the AI explainer uses internal option names, the app table plain ones.
- **Pending for the logs (user said 2026-11-14: update progress and failure logs only when told):** progress log for steps 5 and 6; failure-log entries for S7, S14 (fixed), S2, S8 (open) and the name mismatch.

- **UI feedback round 1 (user, 2026-11-14), done:** (1) "Limits" replaced by an FAQ of expanders (incl. sensitivity); (2) "November 2026 BTO launch" header listing the options with HDB project names (new `hdb_project_name` column in `bto_projects.csv`), links to HDB's Nov 2026 price annex PDF and the HDB Flat Portal (the press-release URL could not be verified: HDB blocks scripts, 403); (3) **fifth option** `similar_price_elsewhere` in `src/household.py`: resale now in another town whose lease-matched (80+ yrs) median is closest to the cheapest BTO estimate. Finding: no town is near $403,000 (closest Choa Chu Kang $600,000; even all-leases the closest is Woodlands $544,000), so the option is labelled "closest price" and shows the gap. For P2 it passes and ranks 2nd; top recommendations and sensitivity flips unchanged; (4) theme in `.streamlit/config.toml` (warm palette, teal sidebar, Nunito Sans / Fraunces fonts), Material icons and a few emojis; no custom CSS (a true wallpaper image would need CSS; not done); (5) sidebar "Useful HDB and CPF tools" links (Flat Portal/HFE, MyNiceHome grants and loans guides, CPF calculators, data.gov.sg resale data, OneMap). Tests now take ~20 s (25 extra benchmarks per evaluation, uncached in tests).
- **UI feedback round 2 (2026-11-14), done:** page order now Launch → Result → Why each option scored (chart) → TLDR (the AI explainer, renamed) → must-have tables → Option details (the numbered expanders, kept under one heading) → FAQ; note that HDB had not released prices when the tool was designed (Oct 2026) and has since published indicative ranges. **Proximity Housing Grant added (user OK):** sidebar "Will you live with or near your parents (within 4 km)?" (No / with $30,000 / near $20,000, from `assumptions.yaml` `proximity_housing_grant_resale`); resale rows in the preferred town only (not the closest-price-elsewhere row); self-declared, no distance check. Rankings unchanged for P1 and P2 at any answer (P2's resale cash $49,179 -> $29,179 near, $19,179 with).
- **Tables trimmed (user, 2026-11-14):** passing table = option, price (BTO with band), cash, monthly, move-in, lease, score, CPF warning only when present; failing table = option + why it fails; full table under "Show all figures".
- **User decision 2026-11-14:** option 5 stays BTO-price-based; the app says the tool does not search for flats within the household's budget and suggests a property agent for that (launch header and FAQ).

**Next:** the user tests the UI (`.venv/bin/streamlit run app.py`). Open decisions: none blocking; (presets confirmed by the user 2026-11-14 "for now"). Step 7 (presentation) on hold; step 8 (wrap-up, push) after it.

Waiting on the user:
1. Save the Nov 2026 launch page (rates for Bayshore Sails, Bayshore Oasis, Merpati Meadow, Toa Payoh Hillside are blank).
2. ~~Project mapping~~ **confirmed by the user 2026-11-14** (BDK01 = Bayshore Oasis, Plus; SBW01 = Sembawang Anchor, Standard). `classification` filled in `bto_projects.csv`; Plus/Prime restriction note shows in the app's option details. `est_completion` set 2026-11-14 with the user's OK: BDK01 2030-01 (38 months), SBW01 2029-09 (34 months), from the Nov 2026 annex. Rankings unchanged; P1 score 0.511 -> 0.551; P2's affordability-weight flip 0.88 -> 0.87. The 42-month build time (app input and sensitivity sweep) now applies only to projects without an HDB estimate, so the sensitivity build-time row no longer moves these two projects.
4. Later decisions are listed in `fable_followup.md` section 7.

Session practice: the user's credits are limited and Claude cannot see usage, so update this section and the progress log at the end of every step, not only at session end.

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
