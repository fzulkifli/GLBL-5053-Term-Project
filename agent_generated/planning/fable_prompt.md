# Prompt for a Claude Fable planning session

> **Provenance:** AI-generated (Claude Code, Opus/Sonnet), 2026-11-14. Written at the user's request so a fresh Claude Fable session can plan the remaining work, and its plan can then be carried out by a cheaper model. Derives from HANDOVER.md, failure_log.md, discount_validation.md and evaluation_findings.md. Not run yet.

**How to use:** in Claude Code run `/clear`, then `/model fable`, then paste everything below the line. Fable writes `agent_generated/planning/fable_plan.md`. Afterwards run `/clear` and `/model default`, and tell the executor: "Read CLAUDE.md, HANDOVER.md and agent_generated/planning/fable_plan.md, then carry out step 1." Give it one step at a time and check each acceptance test.

---

You are the planner and reviewer for a solo student project, not the implementer. Another model (Opus or Sonnet) will carry out your plan. Spend your effort on judgement: method design, finding flaws, prioritising. Do not write production code or edit project files, except the one output file below.

PROJECT: "BTO Decision Support" (GLBL 5053 term project). Singapore tool that compares upcoming BTO flats with buying resale now for one household: resale benchmark from comparable sales, household economics after grants and loan limits, transparent scoring, sensitivity analysis, Streamlit UI, and an LLM explainer constrained to deterministic tools, with guardrails and an evaluation. All 10 stages are built and user-confirmed. Today is 2026-11-14. The deliverables (working demo and presentation) are due around 2026-11-17, so plan for about 3 days of part-time work.

READ FIRST (in this order; stop when you have enough):
1. CLAUDE.md (rules: provenance, hard stops, no invented numbers, config not hard-coded)
2. agent_generated/HANDOVER.md (status, assumptions, open threads)
3. agent_generated/records/failure_log.md (what went wrong, controls, residual risk)
4. agent_generated/analysis/discount_validation.md and agent_generated/curated_data/hdb_nov2026_4room_prices.csv
5. agent_generated/analysis/evaluation_findings.md
6. src/comparables.py, src/benchmark.py, src/household.py, src/scoring.py; config/comparables.yaml, config/assumptions.yaml
DO NOT open raw_materials/*.csv or data/processed/resales.csv in full (about 78k to 243k rows; loading one into context ended an earlier session). If you need facts about the data, run a short pandas command that prints a summary (for example the date range or row counts by town).

TASK 1 (main): design a backtest that replaces the assumed 30% BTO discount with an empirical one.
Today BTO price = lease-matched resale benchmark x (1 - 0.30); the 30% was user-supplied with no source. A one-launch check (Nov 2026) found the model's estimates inside HDB's published ranges, with a real discount of about 31% to 36% against the model's own benchmark. Design the backtest over past launches:
- Which launches fit. The resale data runs 2023-11 to 2026-10, and the comparables ladder needs up to 36 months of history. HDB press-release annexes ("Annex A") give indicative price ranges by project and flat type, plus HDB's chosen nearby resale comparables. Known examples: Jun 2026, Jul 2025, Feb 2024, Dec 2023 on hdb.gov.sg. Say how many launches are enough and what to do about thin early history.
- A point-in-time benchmark: an "as of" date, so only sales before each launch are used. Say where it plugs into src/comparables.py and src/benchmark.py with the smallest change, and how to test for leakage.
- What to measure: the discount against the model's own benchmark (primary) versus against HDB's comparables (secondary, possibly selected to look generous); range midpoint versus range ends; splitting by Standard/Plus/Prime and by town or region.
- How the result should enter the tool: a single number, a value per class, or a range that feeds the sensitivity analysis. Keep the framing "market benchmark plus household fit, with BTO prices assumed until HDB publishes them" unless you argue for a change, which is the user's decision.
- Risks: transcription errors from PDFs, mismatched flat types or areas, small samples, Plus/Prime subsidy clawback.

TASK 2: critic review. List the 5 to 8 most serious weaknesses a professor or examiner would find in the method, the claims or the evaluation, ranked by severity. Include any in the existing docs that overclaim. For each, say whether to fix it in the 3 days (with a concrete fix) or state it as a limitation. Check claims against the code; do not trust the docs blindly.

TASK 3 (short): a presentation storyline of 8 to 12 slides, one line each, built on what exists (the failure log, the evaluation, the discount validation, agent_generated/diagrams/tool_overview.png).

Out of scope unless you argue it beats the above in 3 days: the DCF-based affordability (HANDOVER.md explains why it was deferred), new personas, the free-text question box.

OUTPUT: write one file, agent_generated/planning/fable_plan.md. Start it with a header stating it is AI-generated by Claude Fable, the date, and the files it derives from. Contents:
1. A summary (at most 10 lines) of what to do in the 3 days, in priority order, with rough hours.
2. Executor instructions for Task 1 as numbered steps, each with: the files to create or change, exactly what to do, the acceptance check (a test or a printed figure to verify), and a "STOP: ask the user" marker wherever a decision belongs to the user.
3. The critic review (Task 2).
4. The slide storyline (Task 3).
5. Open questions for the user.
Write the executor steps so a less capable model can follow them without re-deriving your reasoning. Name concrete functions, files and checks. Follow CLAUDE.md's provenance rules in what you tell the executor to do (raw downloads into raw_materials/ unmodified, registered in PROVENANCE.md with URL, date and SHA-256; derived files in agent_generated/ with a header). Make no LLM API calls. Keep your own reading bounded, and don't open files you don't need.

When done, reply with only the path to the file and the summary.
