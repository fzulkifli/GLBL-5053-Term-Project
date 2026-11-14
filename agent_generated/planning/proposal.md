# Proposal: BTO Decision Support (Prototype)

> **Provenance:** AI-generated (Claude Code, 2026-10-20). Derived from [../notes_human/interview_notes_raw.md](../../notes_human/interview_notes_raw.md) and [research_notes.md](research_notes.md). Not yet reviewed by the user.

Solo project, under 4 weeks. Deliverables: working Streamlit demo and a presentation.

## 1. Problem and thesis
**Framing (used consistently in the app, diagram and handover): market benchmark plus household fit, with BTO prices assumed until HDB publishes them.** The tool does not predict a BTO's selling price; it benchmarks comparable resale flats and ranks options for one household.

A household choosing between BTO projects faces three questions: what will it really cost, how long will it wait, and which project fits best. A plain chatbot answers these fluently but with unsupported numbers. This project tests the thesis that **an LLM constrained to explain deterministic tool outputs is more trustworthy than an unconstrained LLM**, using BTO decisions as the case.

## 2. Scope (cut to fit solo, under 4 weeks)
**In scope**
- Frozen HDB resale dataset (data.gov.sg, pulled once, hashed).
- Hand-entered BTO projects from one recent launch, with source URLs. Updated 2026-10-21: the prototype uses the two projects the user supplied (Bedok, Sembawang) from the November 2026 launch, one row per project x flat type in `bto_projects.csv`.
- Resale-equivalent benchmark from comparables (median, IQR, n, confidence flag).
- Effective purchase cost after grants and a simple affordability check.
- Waiting-time cost.
- Fit score = affordability + waiting time (must-haves), weights visible and adjustable.
- Sensitivity analysis with rank-flip points.
- Streamlit form plus ranked results.
- LLM orchestrator/explainer via OpenRouter; evaluation against a plain-LLM baseline.

**Out of scope (documented as future work)**
- Commute, parent proximity, amenities (optional modules, straight-line distance if time allows).
- Critic agent (stretch only).
- Live data, routing APIs, a single predicted "true value".
- **DCF-based affordability** (present value of housing cost against income, including rent during the BTO wait), as a switchable alternative to the current affordability score. Deferred until after stages 9 and 10 (2026-11-07).
- **Value at MOP** (what a BTO flat might be worth when it can first be resold, from similar-age flats) and **"wait for the next launch"** as an option. Neither is built; both are future work (2026-10-22).
- **Two more personas** (low-income first-timers; mid-income couple), restoring the original four.
- **More BTO projects** (the original target was 5 to 8): the table takes extra rows with no code change. Moved to future work 2026-10-21.
- **Coordinate-based comparable matching** (OneMap geocoding of project and resale blocks) in place of town and street-name matching.
- Control for flat model in the benchmark (added 2026-10-21 at the user's request; not implemented). Resale comparables mix flat models (Standard, Improved, New Generation, Model A, Premium Apartment, DBSS, etc.). In older towns like Bedok, flats with more than 80 years of lease left are mostly newer models, so the gap between the lease-matched and all-leases benchmark reflects both lease length and flat type. A later version could filter or group comparables by flat model, or adjust for it, to separate the two effects. Until then the benchmark output carries the note: "Benchmark does not control for flat model; older towns may mix very different flat types."

## 3. Architecture
```
data/raw/            immutable resale pull + hash        (never edited)
data/processed/      cleaned parquet/csv                 (derived, reproducible)
data/bto_projects.csv  hand-entered, with source_url + retrieved_on
config/assumptions.yaml  grants, caps, loan terms, each with source + date
src/ingest.py        paging download + freeze + provenance log
src/clean.py         type casting, lease parsing, validation
src/comparables.py   filters + widening ladder + confidence flag
src/benchmark.py     resale-equivalent benchmark
src/economics.py     grants, effective cost, affordability
src/scoring.py       transparent weighted score
src/sensitivity.py   weight/assumption sweeps, rank-flip points
src/tools.py         the only functions the LLM may call
src/agent.py         orchestrator + explainer (OpenRouter), response cache
app.py               Streamlit UI
eval/                personas, plain-LLM baseline, checks
tests/               pytest per stage
logs/                assumptions + provenance + token usage
```
Principle: every number the user sees comes from `tools.py`. The agent receives tool results as structured JSON and must cite fields from them.

## 4. Stages and checkpoints (hard stop between each)
| # | Stage | Checkpoint to pass |
|---|-------|--------------------|
| 1 | Ingestion and cleaning | Row count matches the API total, raw hash recorded, no nulls in key fields, types correct |
| 2 | Comparable selection | Known test cases return expected counts; widening ladder works; sparse cases get flagged |
| 3 | Benchmark | Hand-computed medians match code on 3 samples |
| 4 | Household economics | Grant eligibility tests at each income boundary; BTO and resale get only their own grants |
| 5 | Scoring | Score is monotone in each input; weights sum to 1 |
| 6 | Sensitivity | Rank-flip point reproduced by brute force on a toy case |
| 7 | UI | Four personas run end to end without errors |
| 8 | Agent orchestration | Agent only calls registered tools; outputs cached |
| 9 | Guardrails | Numeric claims in explanations are checked against tool output; refusals when data is sparse |
| 10 | Evaluation | See section 5 |

## 5. Evaluation (matches the interview answers)
1. **Plain-LLM baseline:** give the same persona and projects to an LLM with no tools. Compare it with the agent on the checks below.
2. **Numeric fidelity:** extract every number in each explanation and check it against tool output. Report the mismatch rate for both systems.
3. **Ranking stability:** report each persona's rank-flip points; show the explainer surfaces them.
Personas: 2 fixed, **illustrative** households for the prototype (see `config/personas.yaml`), chosen to show two typical situations rather than to represent real households: P1 a long-term BTO buyer (minimum acceptable remaining lease 95 years, prefers Sembawang) and P2 a budget-focused resale buyer (open to older flats, prefers Bedok). The original four (low-income, mid-income, high income above the EHG cap, long-wait) and the two earlier drafts are future work.

## 6. Budget and risk
- **Cost:** about $0.30 estimated for a full evaluation run on Haiku 4.5 through OpenRouter, well inside the $1 to $3 cap. Cache every response; log tokens per call; stop at a hard $2 ceiling in code.
- **Risk: grant and ceiling figures conflict across sources.** Mitigation: central config with sources, verified against official pages before stage 4.
- **Risk: no BTO price feed.** Mitigation: small hand-entered table with provenance.
- **Risk: lease gap between BTO and resale comparables.** Mitigation: state it as an explicit assumption; label the benchmark "lease-unadjusted" in v1.
- **Risk: scope creep.** Mitigation: the hard stop between stages and a fixed list of out-of-scope items.

## 7. Suggested 4-week timeline
- Week 1: stages 1 to 3, plus verify official figures.
- Week 2: stages 4 to 6.
- Week 3: stages 7 to 9.
- Week 4: stage 10, presentation, buffer. Critic agent only if everything above is green.

## 8. Open questions for the user
1. Confirm OpenRouter model choice (Haiku 4.5 recommended; check current prices).
2. ~~Which launch should supply the projects?~~ Answered 2026-10-21: the November 2026 launch, two projects.
3. Do you want the four personas defined together next?
