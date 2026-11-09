# Handover: current state

> **Provenance:** AI-generated (Claude Code). Last updated 2026-10-22 (end of session 3). Overwritten at the end of every session, so it always reflects now. Derives from the work in this repo; `handover_2026-10-20.md` and `handover_2026-10-21.md` are older snapshots kept for history. Read this, then [../CLAUDE.md](../CLAUDE.md) and [../PROVENANCE.md](../PROVENANCE.md).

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

87 tests pass (`.venv/bin/python -m pytest tests -q`). Commit at the end of each stage; last commit `7b191e9` plus this handover's commit.

## How the prototype was built (three sessions)
Recorded at the user's request; the reasons are the user's account. Session 1 (2026-10-20): planning, interview, research, proposal. Session 2 (2026-10-20 to 21): stages 1 to 3 and grant verification. Session 3 (2026-10-21 to 22): BTO table, personas, street matching, stages 4 to 8, diagram, framing. Reasons for three sessions: a context-limit failure when the resale CSV was loaded into the chat (so data is handled in code, never pasted), and decision points needing the user (lease filter, neighbour towns, grant figures, personas). This file and CLAUDE.md are what let each new session resume.

## Key decisions and assumptions (all in config files, each with a status)
- **BTO price = lease-matched benchmark x (1 - 0.30).** 30% is user-provided, not sourced (`config/assumptions.yaml` `bto_price_discount`). P1's BTO recommendation holds down to about an 8% discount.
- **BTO build time 42 months from launch** (user-provided), so est. completion 2030-05 for every row. `est_completion` is blank in the CSV (HDB has not published it).
- **Loan model:** grants count toward the down payment; loan = least of 75% LTV, price minus grants, and the 30%-of-income repayment cap; savings cover the rest; 25-year tenure (personas have no ages).
- **Floor areas (assumed, not HDB figures):** 2 ROOM 41, 3 ROOM 65, 4 ROOM 93, 5 ROOM 110 sqm.
- **Scoring defaults (proposed, adjustable):** weights affordability 0.4, waiting 0.3, region 0.3 (normalised); waiting score 0 at 60 months; region 1 / 0.5 neighbour / 0. `config/scoring.yaml`.
- **Personas (illustrative, chosen to show two typical situations, not representative households):** P1 Long-term BTO buyer (Sembawang, minimum lease **95** years), P2 Budget-focused resale buyer (Bedok, no minimum). Both: $6,000 income, $80,000 savings, 4 ROOM, no time pressure. The original four and two earlier drafts are future work.
- **P1 minimum lease, honest record:** at the realistic 80 years, the older Sembawang resale row ranks first (0.617 vs BTO 0.518), because the lease check uses each row's *median* lease (90.4 years) and that flat is affordable. 95 was chosen on 2026-10-21 after seeing this, to make the BTO the recommendation. Do not describe it as a value chosen blind. At 80 the tool legitimately says resale fits P1 better; the user asked that this be recorded openly.
- **"Buy resale now" is a benchmark, not a flat:** the preferred town, the persona's flat type, the BTO's assumed floor area, no street filter, shown twice (lease > 80 years; all leases). It always sits in the preferred town, so it always scores 1.0 on region (a tilt toward resale). The persona's minimum lease filters options but never changes which comparables are chosen.
- Street-level matching: `bto_projects.csv` `nearby_streets`: BDK01 = BEDOK STH RD; UPPER EAST COAST RD (the latter has zero resale rows; Bayshore streets also zero), SBW01 = ADMIRALTY DR; ADMIRALTY LINK. Street step needs >= 30 sales else the town ladder runs.

## Results at defaults (see `agent_generated/sensitivity_report.md`)
P1 recommends the Sembawang BTO (0.52), robust to build time, rate, lease threshold and weights; flips if the discount < ~8%, savings < ~$50K, or minimum lease <= 90. P2 recommends older Bedok resale (0.68); flips to the Sembawang BTO only if the loan rate > ~3.4% or the affordability weight > ~0.87.

## Open threads (what needs the user)
1. **Stage 8 checkpoint.** The live run worked on 2026-11-07 (model id `anthropic/claude-haiku-4.5` was accepted by OpenRouter; its $1/$5 per million token prices in `config/llm.yaml` are still unverified, so the logged cost is an estimate). Responses are cached in `data/llm_cache/` and usage is in `logs/llm_usage.jsonl` (both tracked, no key inside). `.env` holds the user's key (gitignored; Claude has never read it). **Live-run finding for stage 9:** P2's explanation said "$30,821 remaining savings", which the tools never returned (it is $80,000 minus $49,179, computed by the model); it also said P2 has a "preference for no delay" (the persona has no time limit) and implied the other options all fail or wait, though the Sembawang BTO passes the must-haves. Numbers matched the tools otherwise. These are exactly what the stage 9 numeric check and prompt tightening should catch. The user asked whether this is down to the model; the answer so far is partly (a small model), but design matters too, and the model comparison is planned for stage 10.
2. **Push to GitHub.** Claude commits locally only. `origin` (https://github.com/fzulkifli/GLBL-5053-Term-Project, private) was last in sync at `ff37e1e`; many commits since. Run `git push`. Never commit `.env`.
3. **Verify `bto_projects.csv`:** `classification` (Standard/Plus/Prime) and `est_completion` blank on all rows; Sembawang `nearest_mrt` blank; floor areas are assumptions. HDB's BTO pages returned HTTP 503, so no raw copies exist; rows rely on the user's verification.
4. **Decision offered, unanswered:** make the resale option's town selectable, or add a resale row in each BTO's own town, to remove the region bias toward resale.
5. **Fix `notes_human/existing_tools.md` claims** (see framing section). Only the user may edit it, or ask me to append a labelled correction.
6. **Remaining grant/loan uncertainties** (details in `grant_verification.md`): the ceiling revision dates are user-provided and not on a saved official page; the extended-family $24,000 ceiling is unverified; lower ceiling ($8,000) for short-lease/2-room Flexi flats; singles figures conflict; 2.6% loan rate moves quarterly. Grant verification not yet reviewed by the user. `proposal.md`, `workflow.md` not reviewed in full.

## Next steps
1. Stage 9, guardrails: check every number in an LLM explanation against tool output; refuse when data is sparse.
2. Stage 10, evaluation: plain-LLM baseline versus the tool-constrained agent; numeric fidelity; ranking stability (the project's central thesis is still untested). **Also compare models (user's choice, 2026-11-07):** run the same personas and prompts on the current cheap model (Haiku 4.5) and at least one stronger model, with and without the stage 9 guardrails, to separate model choice from design. Each call costs about $0.003 on Haiku; keep the total inside the $2 ceiling and verify each model's price in `config/llm.yaml` first.
3. A validation check the likely reviewer will ask for: compare the 30% discount and the benchmark against HDB's published prices for an earlier launch. Not started.
4. Update `agent_generated/tool_overview.svg` and `.png` when stages 9 and 10 land.
5. Professor deliverables: `agent_generated/progress_log.md` holds the log text and the summary of the user's direction.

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
- Code: `src/` (`clean.py`, `comparables.py`, `benchmark.py`, `household.py`, `scoring.py`, `sensitivity.py`, `llm.py`, `agent.py`; `ingest.py` unused), `app.py`, tests in `tests/`.
- Config: `config/` (`comparables.yaml`, `assumptions.yaml`, `scoring.yaml`, `personas.yaml`, `llm.yaml`).
- Data: `raw_materials/` (frozen, read-only, hashes in PROVENANCE.md), `data/processed/resales.csv` (78,158 rows), `logs/provenance.jsonl`. `data/llm_cache/` and `logs/llm_usage.jsonl` appear on the first live call.
- Notes and outputs: `agent_generated/` (proposal, workflow, research, cleaning report, grant verification, `bto_projects.csv` and review notes, sensitivity report, overview diagram, progress log).
- Commands: see CLAUDE.md. App: `.venv/bin/streamlit run app.py` (local only, http://localhost:8501).
- `pypdf` was installed in `.venv` for the grant PDFs; not in `requirements.txt` (one-off).

## Conventions to keep
- Never edit `notes_human/`. Raw files in `raw_materials/` are add-only. Agent output goes to `agent_generated/` with a provenance header. User reviews live in `review/` as `<name>_review.md` with [bracketed] comments. Update PROVENANCE.md with every file added, moved or derived.
- Do not tune assumptions to produce a desired result; report why and propose a realistic change instead.
- Explain SHA-256 and other jargon briefly; the user is new to some of this.
- Overwrite this file at the end of each session; do not create dated copies.
