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

---

# Follow-up prompt for Fable (session 5, added 2026-11-14)

> AI-generated (Claude Code, Claude Opus 5.5), 2026-11-14, at the user's request. Summarises the session 5 discussion with the user after `fable_plan.md` steps 0 to 3 were carried out. Not run yet.

**How to use:** run `/clear`, then `/model fable`, then paste everything below the line.

---

You are the planner and critic for a solo student project, not the implementer. **Read only this follow-up section of `agent_generated/planning/fable_prompt.md`; ignore the original prompt above it.** Do not write production code or edit project files, except the one output file below. Make no LLM API calls. Never load `data/processed/*.csv` or `raw_materials/*.csv` into context (243k rows ended an earlier session); use a short pandas summary if you need a fact.

PROJECT: "BTO Decision Support" (GLBL 5053). For one household it compares upcoming Singapore BTO projects with buying resale now: resale benchmark from comparable sales, household economics after grants and loan limits, a must-haves-then-weighted score, sensitivity analysis, a Streamlit app, and an LLM explainer limited to deterministic tools. Framing: "market benchmark plus household fit, with BTO prices assumed until HDB publishes them." Today is 2026-11-14; the demo and presentation are due about 2026-11-17. You wrote `agent_generated/planning/fable_plan.md` earlier today.

WHAT HAS HAPPENED SINCE YOUR PLAN (facts; check the code if in doubt):
1. Step 1 done: `select_comparables` and `benchmark` take `as_of` (YYYY-MM); leakage tests pass (93 tests in total).
2. Your critic point 2 was accepted: the user set `street_step.months` to 12. Sembawang now falls back to the 12-month town benchmark ($650,000), so the Sembawang BTO estimate rose from $395,500 to $455,000, which is above all three of HDB's published Nov 2026 Sembawang 4-room ranges. HDB's midpoints imply a 40% to 43% discount against that benchmark; Bedok still fits at 30%. Rankings for P1 and P2 did not change. P1's discount flip point moved from 7%-8% to 19%-20%. Logged as failure F21.
3. Step 2 done: `data/processed/resales_full.csv` holds every sale 2017-01 to 2026-10; the frozen 36-month file is unchanged.
4. Step 3 done: price annexes for seven launches are saved in `raw_materials/hdb_bto_annexes/` (Oct 2024 [prices in Annex B], Feb 2025, Jul 2025, Oct 2025, Feb 2026, Jun 2026) plus `raw_materials/hdb_nov2026_bto_annex_a.pdf`. Not yet transcribed (step 4).
5. The user saved HDB's launch press-release pages (`raw_materials/hdb_bto_launch_pages/`), which give each Plus and Prime project's subsidy recovery rate: the share of the resale price owners repay HDB when they sell after the 10-year MOP. Transcribed in `agent_generated/curated_data/hdb_subsidy_recovery_rates.csv`: 26 rows, Plus 6% to 8%, Prime 9% to 14%, rising over time. The Nov 2026 page is not saved, so the Nov 2026 Plus projects (including Bayshore Oasis) have no rate yet.
6. `agent_generated/` is now split into subfolders (planning, curated_data, analysis, records, outputs, diagrams, archive).

WHAT THE USER AND I AGREED IN DISCUSSION (test these, do not take them as settled):
- The argument for the tool's BTO price assumption rests on testing it: for each past launch, compute the benchmark as of the month before launch and compare the implied price with HDB's published range.
- Proposed narrative: calibrate the discount (perhaps per class) on the six launches Oct 2024 to Jun 2026 only, then apply it unchanged to Nov 2026 as the tool's first real use. The data ends 2026-10, the month before that launch, which matches how a user would meet the tool. Caveat: Nov 2026 has already been looked at (`analysis/discount_validation.md`, and it motivated the street-window change), so it is not a blind test and must be presented that way.
- For Nov 2026 we think we need: the annex (have it), the user's confirmation of the project mapping (BDK01 = Bayshore Oasis, SBW01 = Sembawang Anchor, inferred from unit counts), all seven projects' 4-room rows in the test rather than only the tool's two, annex floor areas instead of the assumed 93 sqm, and the Nov 2026 launch page only if clawback-adjusted figures are shown.
- Subsidy recovery cannot be tested against resale data, because no Plus or Prime flat can be resold before about 2034. The rates can explain why Plus/Prime discounts come out larger, and can adjust what the buyer keeps (saving less the share repaid on resale), as a stated assumption.
- The user wants time for stress-testing the app so it is more intuitive for users. Known friction: the resale option always sits in the preferred town and always scores 1.0 on region; the lease must-have uses a median lease; a single price is shown where a range would be more honest; labels such as "lease-matched" and "benchmark" mean little to buyers; the "Explain this result" button sends one fixed question. My suggested order was backtest first (core claim), then a scripted stress test.

CURRENT USER INPUTS in the app (`app.py` sidebar, lines about 66 to 96): persona selector and reset button; gross household income per month ($1,000 to $16,000); savings, cash plus CPF OA; preferred town; minimum remaining lease (0 = none); must move within N months (0 = no limit); three weight sliders (affordability, waiting, region); BTO price discount slider; BTO build time. Flat type is fixed by the persona (`config/personas.yaml`) and is not an input. Grants assume a first-timer family (`src/household.py`, `ehg_amount`); applicant ages, citizenship mix, first-timer status, parents' location and a monthly housing budget are not asked.

YOU MAY OPEN (stop when you have enough): `agent_generated/planning/fable_plan.md` (your own plan), `app.py`, `config/personas.yaml`, `config/assumptions.yaml`, `src/household.py`, `src/scoring.py`, `agent_generated/curated_data/hdb_subsidy_recovery_rates.csv`, `agent_generated/curated_data/hdb_nov2026_4room_prices.csv`, `agent_generated/records/failure_log.md`. Nothing else unless a specific claim needs checking.

TASKS:
A. **Judge the narrative.** Is "calibrate on six earlier launches, apply to Nov 2026" sound and honest given that Nov 2026 was already seen? Propose the strongest defensible version, the exact claim the presentation may make, and what would falsify it. Say what Nov 2026 actually requires, correcting our list above.
B. **Subsidy recovery.** How should the rates enter: analysis only, an adjustment to effective cost, a per-class discount, or not at all? Watch for double counting (the extra subsidy is already inside the lower BTO price). Recommend one, with the reason.
C. **Input fields.** Design the best configuration of user inputs for this tool. Separate (1) what a household must enter, (2) what is optional with a sensible default, (3) what should be hidden as an expert or assumption setting, and (4) what should not be asked at all. For each field give the label in plain English, the type and range, the default, and why it earns its place (which calculation or must-have it drives). Cover at least: flat type, first-timer status and household type (family, singles, mixed), applicant ages (loan tenure rule), income, savings split between cash and CPF, preferred towns (one or several), parents' town, move-by date, minimum lease, how weights are set (sliders versus a simpler choice such as "what matters most"), and whether the discount and build time belong in front of users. Keep within what the deterministic tools can actually use, and mark anything that needs a model change.
D. **Stress test.** Write a scripted checklist of 10 to 15 scenarios (household inputs plus what a sensible answer looks like) that would expose wrong or confusing behaviour, including edge cases such as income above the grant ceiling, very low savings, Tengah, 3-room and 5-room households, and extreme weights. Rank the known friction points above and add any you find.
E. **Revised priorities.** Given about three days, revise the order of work across: transcription and backtest (plan steps 4 to 6), the Nov 2026 test, input-field changes, stress-test fixes, and the presentation. Give rough hours and say what to drop first.

OUTPUT: write one file, `agent_generated/planning/fable_followup.md`, starting with a header stating it is AI-generated by Claude Fable, the date, and the files it derives from. Sections: 1. Summary (at most 10 lines, priority order, rough hours). 2. Narrative verdict (Task A). 3. Subsidy recovery recommendation (Task B). 4. Input field design (Task C), as a table. 5. Stress-test checklist (Task D). 6. Revised plan (Task E), as numbered executor steps with files, acceptance checks and "STOP: ask the user" markers where a decision is the user's. 7. Open questions for the user. Write for a less capable executor model that has not seen your reasoning. When done, reply with only the path to the file and the summary.
