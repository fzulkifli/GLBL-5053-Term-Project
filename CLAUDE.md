# BTO Decision Support (GLBL 5053 Term Project)

Singapore-focused tool that helps a household judge whether an upcoming BTO project fits them, using official housing data, deterministic calculations, and agentic AI. Full description: [notes_human/project_brainstorming.md](notes_human/project_brainstorming.md).

## Start of session
Read [agent_generated/HANDOVER.md](agent_generated/HANDOVER.md) for current status, blockers and open threads. At the end of a session, overwrite that file (no dated copies) and check that everything important is saved to files.

## Provenance rules (see [PROVENANCE.md](PROVENANCE.md))
- Never edit anything in `notes_human/`. Those are the user's notes. Append only if asked, and label what you added.
- Save downloaded or copied source material in `raw_materials/` only, unmodified, and register it (URL, date, SHA-256) in PROVENANCE.md. Never overwrite a raw file.
- Put everything you write (research, proposals, curated, augmented or synthetic data) in `agent_generated/` (subfolders: `planning/`, `curated_data/`, `analysis/`, `records/`, `outputs/` for script-written reports, `diagrams/`, `archive/`; `HANDOVER.md` stays at the top), with a header stating it is AI-generated, the date, and what it derives from. Keep synthetic data clearly separate from real data.
- To have your file reviewed in detail, the user copies it to `review/` and adds comments in [brackets]. Read the copy, then update the original in `agent_generated/` and log it in PROVENANCE.md.
- Update PROVENANCE.md whenever a file is added, moved or derived.

## Core principles
- Framing, used everywhere (app, diagram, handover): **market benchmark plus household fit, with BTO prices assumed until HDB publishes them.** Value at MOP and "wait for the next launch" are future work, not built.
- Do NOT estimate a single "true value" of a flat. Produce a resale-equivalent benchmark from relevant comparables instead.
- Keep calculations deterministic and separate: resale benchmark, effective purchase cost after grants, household-project fit score, sensitivity analysis.
- The LLM is only an orchestrator and explainer over deterministic tools. It must never make unsupported decisions or invent numbers.
- Fit scoring uses transparent criteria: affordability, commute, waiting time, proximity to parents, amenities, restrictions.
- A critic agent may be added later to challenge weak assumptions, sparse comparables, or overconfident recommendations. Don't build it unless asked.

## Data rules
- Raw data is immutable. Never edit, overwrite, or delete anything in the raw data folder; write cleaned data elsewhere.
- Use a frozen HDB resale dataset for reproducibility and low cost. Don't pull live data unless asked.
- Log every assumption and the source provenance (where a dataset came from, when, what was changed) in a tracked file.

## Workflow (hard stop between stages)
Work in this order:
1. Data ingestion and cleaning
2. Comparable selection
3. Benchmark calculation
4. Household economics
5. Scoring
6. Sensitivity analysis
7. UI
8. Agent orchestration
9. Guardrails
10. Evaluation

Do NOT start the next stage until the current stage has been tested and the user has confirmed the checkpoint. Say which stage you are on and what verification passed.

## Decisions (from interview, see [notes_human/interview_notes_raw.md](notes_human/interview_notes_raw.md))
- Solo, under 4 weeks. Deliverables: working demo + presentation. Plan: [agent_generated/planning/proposal.md](agent_generated/planning/proposal.md). Sources and caveats: [agent_generated/planning/research_notes.md](agent_generated/planning/research_notes.md).
- Stack: Python + Streamlit, pytest for tests.
- LLM: via OpenRouter (OpenAI-compatible endpoint). Key lives in a gitignored `.env`; never write it into any tracked file or note.
- Budget: keep total LLM spend between $1 and $3. Cache every LLM response, log token usage, and stop at a hard $2 ceiling in code.
- Scoring criteria: affordability, waiting time, and region preference (town-level, no geocoding; confirmed 2026-10-20). Commute, parent proximity, amenities are optional. Critic agent is a stretch goal.
- Options compared: each BTO project plus a "Buy resale now" row. "Wait for the next launch" is a stretch item.
- Criterion weights start from logged defaults and the user can adjust them in the UI.
- Evaluation: plain-LLM baseline, numeric fidelity versus tool output, ranking stability.
- Grant amounts, income ceilings and loan terms conflict across sources. Keep them in one config file with source and date; verify against official pages before use. Never hard-code them in logic.
- BTO project data is hand-entered (5 to 8 projects) with source URL and retrieval date.

## Commands
- Clean data (stage 1): `.venv/bin/python -m src.clean` (reads the frozen raw CSV, writes `data/processed/`). Backtest history: `--window-months 120 --tag full` writes `resales_full.csv` beside it
- Tests: `.venv/bin/python -m pytest tests -q`
- Comparables (stage 2): `from src.comparables import load_resales, select_comparables` (parameters in `config/comparables.yaml`)
- Discount backtest: `.venv/bin/python -m src.backtest` (leave-one-launch-out over seven HDB launches; writes `agent_generated/outputs/backtest_results.csv` and `backtest_report.md`; no LLM calls)
- Stress test: `.venv/bin/python -m scripts.stress_test` (scenarios S1 to S17; verdicts in `agent_generated/analysis/stress_test_2026-11.md`)
- Evaluation (stage 10): `.venv/bin/python -m src.evaluate [--estimate | --rescore | --only baseline]` (calls live models, cached, $2 ceiling; writes `agent_generated/outputs/evaluation_report.md`)
- Guardrails (stage 9): `src/guardrails.py`, `guarded_run` wraps the agent (used by the CLI and app); checks every number in the answer against tool output
- Agent (stage 8): `.venv/bin/python -m src.agent --persona P1 --question "..."` (needs `OPENROUTER_API_KEY` in `.env`; cached; $2 ceiling)
- UI (stage 7): `.venv/bin/streamlit run app.py` (tabs: Compare options, Details, 3D map)
- Demo video: in `demo_video/`, `npx remotion studio` (preview) or `npx remotion render BtoDemo ../agent_generated/outputs/bto_demo_video_onetake.mp4 --codec=h264 --crf=18` (one take; `BtoDemoStills` is the screenshot version); re-record with `capture/record_take.py` (steps in `demo_video/README.md`)
- 3D map data: `.venv/bin/python -m src.map3d [--html PATH] [--focus BDK01|SBW01]` (rebuilds `data/processed/map3d/` from `raw_materials/data_gov_sg_2026-11-22/`; the 174 MB Master Plan file is not in git, download steps and SHA-256 check in `config/map3d.yaml`)
- Sensitivity (stage 6): `.venv/bin/python -m src.sensitivity` (writes `agent_generated/outputs/sensitivity_report.md`)
- Scoring (stage 5): `.venv/bin/python -m src.scoring [--affordability W] [--waiting W] [--region W]` (default weights in `config/scoring.yaml`; unset ones keep the default, all are normalised)
- Household economics (stage 4): `.venv/bin/python -m src.household` (personas in `config/personas.yaml`)
- Benchmark (stage 3): `from src.benchmark import benchmark` returns the all-leases and lease-matched summaries side by side

## Working with me
- If an instruction conflicts with a rule in this file, flag the conflict and ask before proceeding.
- Add build/test/run commands to this file once they exist.
- Keep this file short. Remove rules that stop being useful.
