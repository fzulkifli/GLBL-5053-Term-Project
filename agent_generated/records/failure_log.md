# Failure log: what went wrong and how it is managed

AI-generated (Claude Code), 2026-11-09. Derives from the build history recorded in `HANDOVER.md`, `progress_log.md`, `sensitivity_report.md`, the live stage 8 run (`logs/llm_usage.jsonl`, `data/llm_cache/`) and the stage 9 guardrails (`src/guardrails.py`). Not reviewed by the user yet.

**Purpose:** one place to show a reader (professor, presentation audience) what failed, how it was found, what controls exist, and what risk remains. **Add a row or entry whenever something fails or a limit is found.** Keep entries factual; do not remove old ones when fixed.

Status key: **Fixed** (verified by test), **Controlled** (detected or limited, not eliminated), **Open** (known, no control yet), **Assumption** (not a failure, but a number with no source).

## Summary table
| # | Area | What went wrong | Found by | Control | Status | Residual risk / next measure |
|---|---|---|---|---|---|---|
| F1 | LLM | Invented a figure: "$30,821 remaining savings" (savings minus cash needed; no tool returned it) | Live P2 run, 2026-11-07 | `src/guardrails.py` checks every number in the answer against tool output; prompt forbids arithmetic; flagged answers carry a warning | Controlled | Live re-run 2026-11-09 (P2, new prompt): no invented figure, status ok, $0.0109 total spend. One run only: stage 10 should measure the rate across runs and models |
| F2 | LLM | Wrong reason: "household's preference for no delay" when the wait limit was simply unset | Same live run | Prompt: a null limit means no limit, not a preference | Controlled (prompt only) | Live re-run 2026-11-09: reason now "0 months vs 42 months for BTO", correct. One run only; number check cannot catch wrong reasoning, so measure in stage 10 by reading outputs |
| F3 | LLM | Summary named only the top option as passing, loosely | Same live run | Prompt: list every option that meets the must-haves | Controlled (prompt only) | Live re-run 2026-11-09: named the second passing option and why the other two fail; all claims matched the tool output (checked by hand). Not checked in code |
| F4 | LLM | Free-text questions could be off-topic or push the model to invent numbers | Anticipated | CLI takes free text but the app does not; prompt says refuse off-topic; question box deferred until after stage 10 | Open | Test with adversarial questions before adding the box |
| F5 | LLM | Model id and prices in `config/llm.yaml` were unverified (the id worked live) | Config review | $2 hard ceiling in code, worst-case cost checked before every call, cache, usage log | Fixed | Verified 2026-11-09 via OpenRouter's public model list: haiku-4.5 is $1 in / $5 out per million tokens |
| F6 | Loan model | Grants double-counted against the down payment, making BTO look worse than it is | User: "BTO should be cheaper than resale" | Rewritten and tested in `test_household.py` | Fixed | None known |
| F7 | Loan model | Loan was not capped by the 30% repayment limit, so resale failed on a technicality | Persona run | `max_loan` takes the least of 75% of price, price minus grants, and the repayment cap | Fixed | Grant and loan figures still conflict across sources (see A3) |
| F8 | Results | P1 did not get a BTO recommendation at a realistic 80-year minimum lease; it did at 95 | Persona run, stage 5 | Reported honestly: 95 is a user choice, not a neutral default; sensitivity report shows the flip | Controlled | Present the flip point, not just the recommendation |
| F9 | Results | The resale option is a benchmark, always in the preferred town, so it always scores 1.0 on region (biased toward resale) | Review of scoring | Documented | Open | Make the resale town selectable (about 1 hour, deferred) |
| F10 | Results | The lease must-have uses the row's median remaining lease, not each flat's | Review | Documented | Open | Per-flat lease filter (future work) |
| F11 | Data | The Bedok street names `BAYSHORE DR`, `BAYSHORE RD`, `UPPER EAST COAST RD` had no resale rows | Street check, stage 2 | Street step falls back to the widening ladder; user chose `BEDOK STH RD` plus `UPPER EAST COAST RD` | Controlled | Coordinate matching (OneMap) is future work |
| F12 | Data | HDB BTO pages returned HTTP 503; no raw copies saved | Fetch attempt | Project rows rely on the user's verification; source URL and date recorded | Open | Re-fetch and register in PROVENANCE.md if HDB is reachable |
| F13 | Data | Sparse comparables give weak price benchmarks | Design | Confidence flag (high, medium, low, insufficient); guardrail refuses when no option has a price; caveat when the top option is low confidence | Controlled | Refusal path only tested with a faked empty ranking |
| F14 | App | Income showed $6,500 instead of $6,000 (likely a +500 click kept in the browser); could not reproduce | User report | Reset button; widget keys tied to persona id | Controlled | Cause not proven |
| F15 | Process | A `sed -i` failure on macOS skipped a docs update and I reported it as done; noticed and corrected later | Later check | Verify command output before reporting | Fixed | Process lesson: confirm the file changed |
| F17 | Evaluation | Output cap of 700 tokens cut off reasoning models before any text: 12 empty baseline answers (Haiku 5.5, Sonnet 5.5) | Report showed 90% empty answers | Baseline re-run with a 2000-token cap; empty-answer column added to the report | Fixed | Agent conditions still use 700 (no empties seen) |
| F18 | Evaluation | First option-name matcher required exact strings and scored correct answers as wrong ("older/all leases" vs "older / all leases") | Hand-read of the 'misses' | Tolerant matcher; saved answers re-scored with no new API calls | Fixed | Matching is still a rule, not a human judgement |
| F19 | Evaluation | The guardrail and the stage 9 prompt rule showed no measurable effect: 0 of 30 guarded and 0 of 30 stage-8-prompt agent answers contained an ungrounded number | Stage 10 run | Reported as a limitation, not a success | Open | Failure rate of the original problem is unknown; test with more runs, harder personas and adversarial questions |
| F20 | LLM | A plain LLM recommended an option failing the household's must-haves in 30 to 100% of baseline runs (for example an unaffordable BTO) | Stage 10 baseline | The tool-constrained agent named the tool's top option in 60 of 60 runs | Controlled | Only 2 personas; reasons not scored |
| F21 | Benchmark | The BTO row was priced from a 36-month street window (Sembawang $565,000, n 38) while the resale-now row used the 12-month town window ($650,000), so part of the BTO's apparent saving came from older prices. The 31% to 36% "observed discount" in `discount_validation.md` was measured against that stale figure | Fable critic review, 2026-11-14 | User set `street_step.months` to 12 (2026-11-14). Sembawang now falls back to the town step (only 12 street sales in 12 months); Bedok unchanged. Sembawang BTO estimate $395,500 -> $455,000, which is above HDB's published Sembawang 4-room ranges (top $428k to $445k) | Fixed (window); discount question Open | Rankings unchanged. Against the 12-month benchmark the Nov 2026 Sembawang midpoints imply a 40% to 43% discount, so 30% now looks too small for Sembawang. Evaluation (stage 10) was run on the old figures. Backtest (`fable_plan.md` step 5) to settle the discount |
| F22 | Data | The Nov 2026 transcription (2026-11-09) put three projects in the wrong town (Plantation Dew and Chencharu Acres as Sembawang, Merpati Meadow as Bedok) and left out a seventh project, Toa Payoh Hillside (Prime). The discount check compared them with the wrong towns' benchmarks | Fable follow-up review and full re-transcription, 2026-11-14 | All seven launches re-transcribed by script, each price range cross-checked against HDB's comparables table (120 of 121 matched); every row carries `town_basis` | Fixed | Nov 2026 towns are inferred (HDB's annex gives no towns); the basis is stated per row. Transcribe by script with a cross-check, never by hand |
| F16 | Process | Loading the whole CSV into chat hit the context limit in the first session | Session failure | Work from files, handover file, CLAUDE.md for resumption | Fixed | None |

## Assumptions that are not failures but are unsourced
| # | Assumption | Source | Control | Next measure |
|---|---|---|---|---|
| A1 | BTO price = lease-matched benchmark less 30% | User-provided, unsourced | Adjustable in the app; sensitivity sweep; labelled "assumed" everywhere | Checked 2026-11-09 against HDB's published Nov 2026 prices (`discount_validation.md`): model estimates fall inside every published 4-room range; observed discount against the model's benchmark is about 31% to 36%, so 30% is slightly conservative. One launch only; backtest on earlier launches still open |
| A2 | BTO wait 42 months | User-provided average | Adjustable; waiting is a scored criterion | Check against past launch-to-completion data |
| A3 | Grants, income ceilings and loan terms conflict across sources | `config/assumptions.yaml`, each with source and status | Single config file; never hard-coded | Verify against official HDB pages |
| A4 | Floor areas for BTO rows (2-room 41, 3-room 65, 4-room 93, 5-room 110 sqm) | Assumed | Column named `floor_area_sqm_assumed` | Verify |
| A5 | Personas P1 and P2 are illustrative | User-supplied | Stated in handover and proposal | Do not present as validation |

## How failures are found (methods used so far)
1. Live runs against both personas, reading the full answer against the tool output.
2. Replaying saved answers through the checker (stage 9 tests use the real P2 failure text).
3. The user spotting results that contradict common sense (BTO cheaper than resale).
4. Sensitivity analysis showing where a recommendation flips.

## Template for new entries
| F# | Area | What went wrong | Found by | Control | Status | Residual risk / next measure |
