# Interview Notes (raw)

> **Provenance:** Human-sourced. The answers are the user's own; Claude Code transcribed them verbatim into this file. Only the "Implications" section at the end is AI-written.

Date: 2026-10-20. Source: Q&A between the user and Claude Code in VS Code. Answers recorded as given.

## Round 1: context
- Final deliverable: working prototype/demo + presentation.
- Team/time: solo, under 4 weeks.
- Primary user: instructor/class demo personas (a few fixed example households used for evaluation).
- BTO data for upcoming projects: "Not sure". Needs research (HDB launch pages, data.gov.sg availability).

## Round 2: scope and behaviour
- Must-have scoring criteria: waiting time, affordability.
- Nice-to-have (not selected as must-have): commute, proximity to parents, amenities, restrictions.
- Geo method: straight-line distance (free, deterministic, reproducible).
- UI: form plus ranked results.
- Evaluation: (1) compare against a plain LLM, (2) numbers match deterministic code, (3) ranking stability under sensitivity analysis. Guardrail adversarial tests not selected.

## Round 3: technical
- Stack: Python + Streamlit.
- LLM provider: user chose Claude API, but then said they have an OpenRouter API key with $40 on it. So calls go through OpenRouter (OpenAI-compatible endpoint, can route to Claude models).
- Critic agent: stretch goal only.
- Budget: keep total project spend between $1 and $3 for now.

## Implications (AI-written, not the user's words)
- Spend cap is a hard constraint: cache LLM outputs, use a cheap model, keep the number of live calls small, log token usage.
- The API key must live in a gitignored .env file, never in the repo or notes.
- With only two must-have criteria, scoring v1 = affordability + waiting time; other criteria are optional modules.
- Personas are fixed, so evaluation can be fully reproducible.
- Upcoming-BTO data source is unresolved; research needed.
