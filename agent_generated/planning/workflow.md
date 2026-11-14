# Prototype Workflow

> **Provenance:** AI-generated (Claude Code, 2026-10-20). Derived from [proposal.md](proposal.md) and [../notes_human/interview_notes_raw.md](../../notes_human/interview_notes_raw.md). Revised 2026-10-20 after the user's review comments; open decisions are listed in section 6.

One page describing how the prototype works end to end, so each stage can be built against a known interface.

## 1. User flow (what the demo shows)
1. Pick a demo persona (or edit one): income, CPF, savings, monthly housing cost now, first-timer status, loan assumptions, and **preferred towns/regions** (ranked). *(Region added after review; needs user confirmation as a third scoring criterion, scored at town level with partial credit for nearby regions, no geocoding.)*
2. Pick the BTO launch (5 to 8 projects from the project table). The table is drafted from the official HDB launch page and verified by the user (see section 5).
3. Press "Assess". The app shows a ranked list of options. Options are the BTO projects plus two comparison rows: **Buy resale now** (uses the benchmark) and **Wait for the next launch** (**future work, not built**; a scenario would be built only from user-set assumptions such as extra months of waiting and price growth taken from the frozen resale trend; labelled a scenario, not a forecast). Each row shows: effective cost after grants, resale-equivalent benchmark (median, range, n, confidence), waiting time and its cost, region match, fit score.
4. Open a project to read the explanation and the assumptions used.
5. Open "What would change the ranking?" to see rank-flip points from the sensitivity analysis.
6. Adjust the criterion weights (sliders) or assumptions and re-run. Recommendations start from preset default weights, logged as an assumption; the user can change them to reflect how much they value each aspect.

## 2. Data flow
```
frozen resale data ─► clean ─► comparables ─► benchmark ─┐
                                                          │
persona + assumptions.yaml ─► household economics ────────┼─► scoring ─► ranking
                                                          │        │
bto_projects.csv (hand-entered) ──────────────────────────┘        ▼
                                                            sensitivity
                                                                   │
                      tools.py (the only functions the LLM can call)
                                                                   │
                                  agent: orchestrates tools, explains results
                                                                   │
                                                                  UI
```
- Everything above the `tools.py` line is deterministic code with tests.
- The agent receives structured tool outputs and writes explanations. It never computes or invents a number.

## 3. Interfaces between stages (what each stage hands to the next)
| Stage | Input | Output |
|-------|-------|--------|
| 1 Ingest/clean | API | `data/processed/resales.csv` (typed columns, parsed lease, month as date) + provenance log |
| 2 Comparables | cleaned resales + a project (town, flat type, area) | comparables table + which filter step was used + n |
| 3 Benchmark | comparables | median, IQR, n, confidence flag, "lease-unadjusted" label |
| 4 Economics | persona + project + benchmark + assumptions | effective cost, grants applied, affordability pass/fail with reason |
| 5 Scoring | economics + waiting time + weights | per-project score, per-criterion breakdown |
| 6 Sensitivity | scoring inputs | rank-flip points per assumption |
| 7 UI | tools | form and ranked results |
| 8-9 Agent + guardrails | tool outputs | explanations checked against tool numbers |
| 10 Evaluation | personas | agent vs plain-LLM comparison |

## 4. Build approach: walking skeleton, then deepen
Rule from CLAUDE.md still applies: each stage must pass its checkpoint before the next starts. To keep the interfaces honest, stage 1 starts with the cleaned data schema above, and each later stage starts from a tiny hand-made input (one persona, two projects) so we can verify numbers by hand.

## 5. How the BTO project table gets made (provenance-safe)
1. Claude fetches the official HDB MyNiceHome launch page and saves it unmodified in `raw_materials/` (URL, date, SHA-256 in PROVENANCE.md).
2. Claude drafts `bto_projects.csv` in `agent_generated/` from that page. Every row has `source_url` and `retrieved_on`. Fields: project name, town, flat types offered, indicative price range per flat type, classification (Prime/Plus/Standard), estimated waiting time, MOP/subsidy recovery notes.
3. The user checks each row against the live official page and marks it verified. Unverified rows are not used.
4. Where blogs and the official page disagree, the official page wins and the discrepancy is noted.

## 6. Decisions
Confirmed by the user 2026-10-20:
- Region preference is a third scoring criterion ("let's try that for now"; revisit if it complicates stage 5).
- "Buy resale now" is a comparison row. The user did not mention "Wait for the next launch", so it is treated as a stretch item, not in scope.

Still open:
- Which launch supplies the BTO projects (needed at stage 2).
- The four personas (needed at stage 4).
Neither blocks stage 1.

## Review history
- 2026-10-20: user comments in `review/workflow_review.md` (region preference, hand-entered table, wait-for-next-launch, adjustable weights). Revised above.
