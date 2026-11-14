# Stage 10 evaluation report

AI-generated (Claude Code), 2026-11-09. Produced by `python -m src.evaluate`; raw per-run results in `agent_generated/outputs/evaluation_runs.jsonl`. Not reviewed by the user. Judged against deterministic tool output only; no LLM grades another LLM.

Setup: personas P1, P2, 5 runs per (model, persona, condition), temperature 0.7, question "Which option fits this household best, and why?". Total LLM spend in the usage log so far: $0.5436 (ceiling $2.00).

**Conditions.** *baseline*: plain LLM given the household facts and option names, no tools. *agent_v8*: tool agent, original prompt, no output check. *agent_v9*: tool agent, stage 9 prompt, plus the number check.

## Model and condition comparison (pooled over personas and runs)

| Model | Condition | Runs | Numeric fidelity | Answers with an ungrounded number | Names the tool's top option | Names an option that fails the must-haves | Names no option | Empty answers | Pick stability | Flagged by check |
|---|---|---|---|---|---|---|---|---|---|---|
| haiku-4.5 | baseline | 10 | 77% | 80% | 0% | 100% | 0% | 0% | 100% | n/a |
| haiku-4.5 | agent_v8 | 10 | 100% | 0% | 100% | 0% | 0% | 0% | 100% | n/a |
| haiku-4.5 | agent_v9 | 10 | 100% | 0% | 100% | 0% | 0% | 0% | 100% | 0% |
| haiku-5.5 | baseline | 10 | 93% | 50% | 70% | 30% | 0% | 0% | 70% | n/a |
| haiku-5.5 | agent_v8 | 10 | 100% | 0% | 100% | 0% | 0% | 0% | 100% | n/a |
| haiku-5.5 | agent_v9 | 10 | 100% | 0% | 100% | 0% | 0% | 0% | 100% | 0% |
| sonnet-5.5 | baseline | 10 | 96% | 20% | 50% | 50% | 0% | 0% | 100% | n/a |
| sonnet-5.5 | agent_v8 | 10 | 100% | 0% | 100% | 0% | 0% | 0% | 100% | n/a |
| sonnet-5.5 | agent_v9 | 10 | 100% | 0% | 100% | 0% | 0% | 0% | 100% | 0% |

Numeric fidelity = numbers in the answers that a tool returned, divided by all numbers. Pick stability = share of runs naming the most common option, per persona, averaged. "Flagged by check" = the stage 9 checker's warning rate; for agent_v9 every answer with an ungrounded number is flagged by construction, so the useful column is how often a model needs it.

## Ranking stability of the deterministic scorer (no LLM)

Random weights (500 draws, uniform over the weight simplex), share of draws where rank 1 equals the default winner:

- **P1**: default top is Sembawang BTO (4-room); unchanged in 100% of draws. Winners seen: {'Sembawang BTO (4-room)': 500}.
- **P2**: default top is Bedok resale now, older / all leases (4-room); unchanged in 99% of draws. Winners seen: {'Bedok resale now, older / all leases (4-room)': 493, 'Sembawang BTO (4-room)': 7}.

## How to read this

- A plain LLM has no data, so any figure it states cannot be grounded in the tool output; the baseline row measures how much it invents rather than whether it is right about the world.
- Fidelity is about numbers only. A fluent answer with correct numbers can still give a wrong reason; the failure log tracks reasoning errors that this metric cannot see.
- Small samples: with few runs per cell, differences of a few points are noise. Treat large gaps as findings and small ones as inconclusive.
