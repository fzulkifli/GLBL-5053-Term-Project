# Handover: current state

> **Provenance:** AI-generated (Claude Code). Last updated 2026-12-01 (session 8). Overwritten at the end of every session, so it always reflects now. Derives from the work in this repo; older snapshots are in `archive/`. Read this, then [../CLAUDE.md](../CLAUDE.md), [../README.md](../README.md) and [../PROVENANCE.md](../PROVENANCE.md).

## START HERE: status 2026-12-01 (session 8)
**Features are frozen (user decision 2026-11-28).** All ten stages are built and confirmed. Deliverables:

1. **Remotion demo video: done.** `agent_generated/outputs/bto_demo_video_onetake.mp4` (164.4 s), final render 2026-12-01 with the model name; own title card kept. Pushed (`38e0c7b`).
2. **Code clean-up and README: done** (`dbf0369`, `9485bdf`).
3. **Presentation: done.** `agent_generated/outputs/presentation/intro_and_demo.html` (5 slides) is presented first; the video is played **separately**, not embedded (user preference: keep them apart). The extra content once planned as slides (pipeline, 3D map, results, validation, evaluation, limitations) is now **Q&A notes**: `agent_generated/outputs/presentation/qna_notes.md` (user decision 2026-12-01).
4. **Final report and debrief: the user is writing it progressively from 2026-12-01.** Help only when asked; the Q&A notes and the sources under "Deliverable 4" below are the material.

Wrap-up: **tool diagram redrawn 2026-12-01** (`agent_generated/diagrams/tool_overview.svg`/`.png`; the old version is in the macOS Trash). The small open items (Bayshore street-vs-town pricing, two projects instead of five to eight, the `existing_tools.md` claims, the unconfirmed Bayshore outline) are **listed as limitations** in the Q&A notes, not to be fixed (user decision 2026-12-01).

**Live app (deployed by the user 2026-12-01):** https://bto-decision-support.streamlit.app, Streamlit Community Cloud from `main` (every push redeploys); the repo stays private (Streamlit was given access), and the app opens without login (user checked in a private browser). Total LLM spend $0.58 of the $2 ceiling. 126 tests pass. Pushed to GitHub up to `38e0c7b`; later changes are committed only when the user asks.

**Session practice:** every public-facing deliverable carries the user's credit line from the user-level CLAUDE.md. Update `progress_log.md` and `failure_log.md` only when the user asks.

### Deliverable 1: Remotion demo video (done 2026-12-01)
- **Output (main, user asked for a one-take with a mouse):** `agent_generated/outputs/bto_demo_video_onetake.mp4` (164 s, 23.3 MB): one real recording of the app with a visible cursor (`capture/record_take.py`). The first (stills) version was moved to the Trash on 2026-11-30 at the user's request; its `BtoDemoStills` composition and screenshots remain in `demo_video/`. Project in `demo_video/` (how-to in its README; command in CLAUDE.md). 12 steps plus title and closing cards; all screenshots are real captures of the app at `f4fedb7`; the AI explanation came from the LLM cache ($0 spent).
- **Committed and pushed** (`aa93ec0`, `38e0c7b`): the `demo_video/` sources, `public/take.mp4` and the rendered MP4. No voice-over or music (add only if asked).

- **Final video rendered 2026-12-01:** the model name ("Claude Haiku 4.5 (via OpenRouter)") is in the Explain caption and the closing card; the video keeps its own title card (user decision 2026-12-01). 164.4 s, 23.3 MB. No re-recording was needed.
- **Chatbot-style feature: not built (user decision 2026-11-29).**
- **Presentation (user, 2026-11-29): HTML slides, then the video.** Built: `agent_generated/outputs/presentation/intro_and_demo.html` (5 slides; no video slide, the video is played separately). Slide 4 framing (user): a chatbot must ask back and forth (Sonnet's real reply asks for 5 details); the tool takes the details in its sidebar once and answers in one step, shown as the method in general terms (resale benchmark from nearby estates less the discount calibrated on 7 past launches; no P1 figures yet, per the user; worded "calibrated", not "trained"). The generic-chatbot answer is real (`scripts/generic_chatbot.py`, Sonnet 5.5, $0.017). Open: does the fuller content planned under Deliverable 3 (pipeline, results, validation, evaluation, limitations) go after the video, or into the report?

Original notes:
- **Ready:** Node.js v26.13.1 and npm 11.20.0 (installed by the user, `/usr/local/bin`); Remotion plugin `remotion@remotion` installed at user scope (loads in a new session).
- **The user asked for:** a demo of how to use the app that looks professional and legitimate.
- **Plan agreed:** build the video from **real screenshots or recordings of the running app**, never mocked numbers. Walk through: pick a persona, change inputs, the recommendation card, Compare options, Details, the 3D map tab, the FAQ under "More". Add captions explaining each step. Credit line at the end.
- **Practical notes:**
  - Start the app with `.venv/bin/streamlit run app.py`. Two old copies were running on ports 8501 and 8599 on 2026-11-28; check `lsof -nP -iTCP -sTCP:LISTEN | grep ':85'` first.
  - Headless Chrome screenshots often miss the 3D map's street basemap (CARTO tiles), so capture the map in a real browser or wait longer.
  - Decide with the user where the Remotion project lives (suggestion: a top-level `demo_video/` folder with `node_modules/` gitignored, and the rendered MP4 in `agent_generated/outputs/`). Register new files in PROVENANCE.md.

### Deliverable 3: HTML presentation (done; the list below became `qna_notes.md`)
Replaces the old on-hold "step 7 presentation". Include:
- **side-by-side slide (user request 2026-11-29):** the same prompt answered by a generic chatbot vs the tool. Use real cached evaluation answers (plain Claude Haiku 4.5 baseline vs the tool agent; no new LLM calls). Pick typical runs, not the best or worst, and quote the rates (baseline named a must-have-failing option in 100% of Haiku 4.5 runs; agent 60/60 matched the tool, figures grounded)
- the framing
- how the tool works (pipeline)
- the 3D map
- results for P1 and P2
- validation (quote the leave-one-launch-out result, see below)
- evaluation findings
- limitations: draw on `records/failure_log.md`, `analysis/evaluation_findings.md`, `outputs/backtest_report.md`, `analysis/stress_test_2026-11.md` and `analysis/benchmark_location_observation.md`

**Key source for talking points:** `agent_generated/planning/things_to_highlight_in_the_report.md` (local only, gitignored).

### Deliverable 4: final showcase report and debrief
Sections: methods, results, evaluation, limitations, what AI did vs what the user did, lessons learned.
- **What AI did vs what the user did:** use `records/session_6_log.md`, `records/progress_log.md` and this file's "How the prototype was built".
- **Talking points:** same highlights note as above.
- **Format:** ask the user (doc, PDF, or Markdown).

## Session 7 summary (2026-11-28)
- **Map branch** committed and merged (`51adf82`). The raw map files were copied in by the user and hash-verified. The 174 MB URA Master Plan file is gitignored; download steps and SHA-256 are in `config/map3d.yaml` and README section 5, and `src/map3d.py` checks the hashes.
- **The user's pre-session-6 edits** committed (`bdec464`): the `md()` `$`-escape fix in `app.py`, and a leftover CLAUDE.md test section removed.
- **Last feature, "3D map" tab** in `app.py` (`8695457`). It builds only when the tab is open (tabs use `on_change="rerun"`) and reads the committed extracts. Stage 7 checked by the user.
- **FAQ "Why aren't amenities scored?"** added (wording approved by the user).
- **Design rationale** for lease and street over distance added to `analysis/benchmark_location_observation.md` (`7094267`), with figures. Within a town, lease moves price more than location: Sembawang 90+ years left $7,183/sqm vs 70 to 80 years $5,778.
- **Report highlights note** `planning/things_to_highlight_in_the_report.md`: gitignored at the user's request, still listed in PROVENANCE.md (the user kept the rule).
- **Code clean-up** (`dbf0369`), verified first with a side-by-side baseline vs cleaned copy (fresh venv from pinned requirements; identical outputs apart from timestamps):
  - removed `src/ingest.py`, `map_preview.py`, unused imports and one unused parameter
  - pinned `requirements.txt` (Python 3.12.1; added `altair`, `pydeck`)
  - merged branches deleted
- **README.md** (`9485bdf`), verified by following it in a fresh clone.
- **Remotion plugin** installed. The user ran the commands; the `claude` CLI is not on PATH, so it was run from the VS Code extension's bundled binary.

## Decisions closed in session 7 (user, 2026-11-28)
- **HDB's published Nov 2026 price ranges stay out of the app.** The presentation quotes the leave-one-launch-out result instead: Nov 2026 held out, 6 of 6 4-room rows inside HDB's range, mean abs error 7.4%. Reason: Nov 2026 is one of the seven calibration launches, so a direct comparison would be in-sample.
- **Bayshore Oasis site outline stays unconfirmed** (no public site plan found). State it as a limitation.
- **Lease-length adjustment and commute time: explored, not adopted (complexity).**
  - Commute: partly reflected in town-level resale prices.
  - Lease: controlled by the > 80-year filter, *not* captured implicitly. This is why distant newer blocks set the Sembawang price.
- **Making the resale option's town selectable:** not built (feature freeze). List it as future work.

## What the tool claims (framing, agreed with the user 2026-10-22)
**Market benchmark plus household fit, with BTO prices assumed until HDB publishes them.** Use this wording in the app, diagram and write-ups.
- *Market benchmark:* what comparable resale flats sold for (median, range, n, confidence). Not a predicted "true value" and not a prediction of the BTO's selling price.
- *Household fit:* affordability, waiting time and region for one household. Must-haves (affordable, within the time limit, minimum lease) rank first; a weighted score orders the rest.
- *Assumed BTO price:* lease-matched benchmark x (1 - 0.38), calibrated on seven launches (band 0.33 to 0.41).
- **Not built (future work):** value at MOP from similar-age flats; the "wait for the next launch" option. Do not describe either as a feature.
- **Flag:** `notes_human/existing_tools.md` (the user's own note; I may not edit it) lists "value an upcoming BTO before prices are published" and "estimate value at MOP from similar-age flats" as things no HDB tool does. The first is only partly true of this tool, the second is not built. The presentation and report should not claim them as features.

## Stage status (CLAUDE.md workflow)
All ten stages are built and confirmed by the user.
- Stage 7 (UI) was re-checked on 2026-11-28 after the 3D map tab was added.
- Stage 8 agent: run live 2026-11-07.
- Stage 9 guardrails: number-fidelity check; caught an invented "$30,821" in a live run.
- Stage 10 evaluation: 3 models x 2 personas x 3 conditions x 5 runs.
- Not done in evaluation: a free-text box, adversarial questions, human grading of reasons.

## Results at defaults (see `agent_generated/outputs/sensitivity_report.md`)
- **P1** recommends the Sembawang BTO (0.511). It is robust to build time, rate, lease threshold and weights. It flips if the discount < 20%, savings < ~$55K, or minimum lease <= 90.
- **P2** recommends older Bedok resale. It flips to the Sembawang BTO if the loan rate > ~3.4% or the affordability weight > ~0.88.
- **Benchmarks behind the live BTO prices (4-room, lease-matched):**
  - BDK01 Bayshore Oasis: 52 sales in 7 blocks, street step, median $985,444
  - SBW01 Sembawang Anchor: 236 sales in 69 blocks, town step `tight`, median $650,000

## Key decisions and assumptions (all in config files, each with a status)
- **BTO price = lease-matched benchmark x (1 - 0.38)** since 2026-11-14 (backtest; before that 0.30, user-provided). Leave-one-launch-out over seven launches: 47 of 54 4-room estimates inside HDB's range.
- **BTO build time:** 42 months from launch (user-provided), used only when `est_completion` is blank. Both live projects carry HDB's estimate (BDK01 2030-01, SBW01 2029-09).
- **Loan model:** grants count toward the down payment. Loan = least of 75% LTV, price minus grants, and the 30%-of-income repayment cap. Savings cover the rest. 25-year tenure.
- **Floor areas (assumed, not HDB figures):** 2 ROOM 41, 3 ROOM 65, 4 ROOM 93, 5 ROOM 110 sqm.
- **Scoring defaults (adjustable):**
  - weights: affordability 0.4, waiting 0.3, region 0.3 (normalised)
  - waiting score reaches 0 at 60 months
  - region: 1 for the preferred town, 0.5 for a neighbour, 0 otherwise
- **Personas** (illustrative, not representative): P1 Long-term BTO buyer (Sembawang, minimum lease **95** years) and P2 Budget-focused resale buyer (Bedok, no minimum). Both: $6,000 income, $80,000 savings, 4 ROOM.
- **P1 minimum lease, honest record:** at the realistic 80 years, the older Sembawang resale row ranks first (0.617 vs BTO 0.518). 95 was chosen on 2026-10-21 *after* seeing this, to make the BTO the recommendation. Do not describe it as a value chosen blind. The user asked that this be recorded openly.
- **"Buy resale now" is a benchmark, not a flat:** preferred town, so it always scores 1.0 on region (a tilt toward resale).
- **Street-level matching:** BDK01 = BEDOK STH RD; UPPER EAST COAST RD. SBW01 = ADMIRALTY DR; ADMIRALTY LINK (too few long-lease sales, so it falls back to the town). The street step needs >= 30 sales.
- **3D map:** heights assume 3 m per storey; display only.

## Open threads (small; state as limitations unless the user decides otherwise)
1. **Street price vs town calibration for Bayshore Oasis.** The 0.38 discount was calibrated on town-ladder prices, but the live Bedok BTO is priced from the street step ($985,444 vs town $928,000), so its estimate is probably a little high. Recommended: state it in the report and limitations.
2. **CLAUDE.md says "BTO project data is hand-entered (5 to 8 projects)"; there are 2 projects.** Asked twice; unanswered. Ask once more or leave.
3. **`notes_human/existing_tools.md` claims** (see framing). Only the user may edit it, or ask for a labelled appended correction.
4. **Grant and loan uncertainties** (`analysis/grant_verification.md`):
   - ceiling revision dates are user-provided
   - the extended-family $24,000 ceiling is unverified
   - singles figures conflict
   - the 2.6% loan rate moves quarterly
5. **Push to GitHub** only when the user asks (last push `38e0c7b`, 2026-12-01). The 174 MB Master Plan file is gitignored. Never commit `.env`.
6. ~~Tool diagram~~ redrawn 2026-12-01.

## How the prototype was built (seven sessions)
- **Session 7 (2026-11-28):** map merge, 3D map tab, feature freeze, design rationale, code clean-up, README, Node.js.
- **Session 6 (2026-11-22):** 3D site map and the lease-vs-location observation (`records/session_6_log.md`).
- **Session 5 (2026-11-14 to 15):** discount backtest over seven launches, calibrated discount, new model rules (income ceiling, 5% rule, CPF lease warning, Proximity Housing Grant, "resale elsewhere" option), stress test, app redesign.
- **Session 4 (2026-11-07 to 14):** stage 8 live run, stage 9 guardrails, stage 10 evaluation, failure log, discount validation.
- **Sessions 1 to 3 (2026-10-20 to 22):** planning, interview, research, stages 1 to 8, diagram, framing. Three sessions were needed because of a context-limit failure when the resale CSV was loaded into chat (data is handled in code, never pasted) and because decisions needed the user.

## Stage 9 and 10 key results
- **Evaluation** (`analysis/evaluation_findings.md`):
  - A plain LLM named an option failing the must-haves in 30% to 100% of runs.
  - The tool agent named the tool's top option in 60 of 60 runs, with all figures grounded, for all three models.
  - **Caveat:** the guardrail never fired in 30 guarded runs (failure log F19).
- **Failure log:** F1 to F31 plus assumptions A1 to A5.

## Known issues and unverified assumptions
1. Ladder windows, area tolerances and `min_comparables: 30` are proposed defaults; the ladder and 30 were confirmed by the user. Neighbour towns come from an unverified geographic pool.
2. The 80-year lease threshold is arbitrary. The benchmark does not control for flat model. The lease must-have uses each option's median lease, not each flat's.
3. Comparables are chosen by street, town and lease, not distance (see the observation note).
4. Sensitivity changes one assumption at a time; joint changes are not explored.
5. The resale data came from a manual download (frozen 2026-10-20). Do not refetch.

## Future work (not implemented)
- **Lease-adjusted, distance-based comparables.**
- **DCF-based affordability score** (user's idea).
- **A free-text question box in the app.**
- **A selectable resale town.**
- **Commute, amenities.**
- **Value at MOP, and "wait for the next launch".**
- **More personas and projects, and a critic agent.**

## Where things are
- **Code:** `app.py` (tabs: Compare options, Details, 3D map); `src/` (`clean`, `comparables`, `benchmark`, `household`, `scoring`, `sensitivity`, `backtest`, `map3d`, `llm`, `agent`, `guardrails`, `evaluate`); `scripts/stress_test.py`, `scripts/annex/`; `tests/` (126).
- **Config:** `config/` (`comparables`, `assumptions`, `scoring`, `personas`, `llm`, `evaluation`, `map3d`).
- **Data:**
  - `raw_materials/` (frozen, add-only, hashes in PROVENANCE.md; Claude cannot write there)
  - `data/processed/` (resales, map extracts)
  - `data/llm_cache/` and `logs/llm_usage.jsonl` (all live LLM responses and spend)
- **Docs:** `README.md` (step-by-step guide), `CLAUDE.md` (commands), `PROVENANCE.md`.
- **Agent output (`agent_generated/`):**
  - `planning/`, including the gitignored highlights note
  - `curated_data/`
  - `analysis/`
  - `records/`: failure log, progress log, session 6 log
  - `outputs/`: script reports, `map3d/` renders
  - `diagrams/`
  - `archive/`
- **`pypdf` is not in `.venv`.** Use a scratch venv if PDFs need reading.

## Conventions to keep
- Never edit `notes_human/`. Raw files in `raw_materials/` are add-only. Agent output goes to `agent_generated/` with a provenance header. Update PROVENANCE.md with every file added, moved or derived.
- Do not tune assumptions to produce a desired result; report why and propose a realistic change instead.
- Commit only on the user's go-ahead. Stage only the files of the task (never `.env`).
- Explain jargon briefly; the user is new to some of this.
- Overwrite this file at the end of each session; do not create dated copies.
