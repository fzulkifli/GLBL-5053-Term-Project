# Handover: current state

> **Provenance:** AI-generated (Claude Code). Last updated 2026-10-21 (session 3: BTO table drafted, street-level matching built; waiting for user to verify). Overwritten at the end of every session, so it always reflects now. Derives from the work in this repo; the dated `handover_2026-10-20.md` and `handover_2026-10-21.md` are older snapshots kept for history. Read this, then [../CLAUDE.md](../CLAUDE.md) and [../PROVENANCE.md](../PROVENANCE.md).

## Done
- **Planning:** project description, interview, research, proposal, workflow (`notes_human/`, `agent_generated/`). Decisions are recorded in CLAUDE.md.
- **Stage 1, ingest and clean (confirmed by the user).**
  - Frozen raw CSV: `raw_materials/ResaleflatpricesbasedonregistrationdatefromJan2017onwards.csv`. 243,176 rows, SHA-256 `c10cc119d028f884a873eb945db23402f34c2c7bb263f5228834fb5567e6e72d`, read-only, registered. The invalid partial download and the 503 page were deleted by the user.
  - `src/clean.py` keeps the last 36 months (2023-11 to 2026-10): 78,158 rows, 0 failed validation, 79 exact-duplicate rows flagged (not removed). Output: `data/processed/resales.csv`, `exclusions.csv`; report: `agent_generated/cleaning_report.md`. Storey is kept as `storey_mid` only (the midpoint of the `storey_range` band, e.g. 8 for "07 TO 09"); `storey_low` and `storey_high` were dropped at the user's request on 2026-10-21.
- **Stage 2, comparable selection (built and tested).** `src/comparables.py` plus `config/comparables.yaml`: a four-step widening ladder, minimum 30 comparables, confidence flag high / medium / low / insufficient.
- **Stage 3, benchmark (built, tested, and verified by the user on 2026-10-21).** `src/benchmark.py` returns two summaries side by side for a project: `all_leases` (headline, labelled "lease-unadjusted") and `lease_matched` (only sales with more than 80 years left; threshold `lease_matched_min_years` in `config/comparables.yaml`). Each has median, IQR (linear interpolation), n, ladder step, confidence; the gap between them is reported. `select_comparables` gained an optional `min_remaining_lease_years`. This follows the user's go-ahead on 2026-10-21 to "run both ways".
- **Grant, income-ceiling and loan figures verified against official sources (2026-10-21).** Raw copies in `raw_materials/official_grants_2026-10-21/` (read-only, hashes in PROVENANCE.md); values in `config/assumptions.yaml` with a status per item; narrative in `agent_generated/grant_verification.md`. Resolved: the BTO, resale-grant and HDB-loan family income ceiling is now **$16,000** (was $14,000; HDB Annex A); EHG max is **$120,000** for first-timer families (the $80,000 table is outdated); HDB loan LTV is **75%**, rate 2.6%, MSR 30%. Not yet reviewed by the user.
- **Session 3 (2026-10-21).** Drafted `agent_generated/bto_projects.csv` (2 projects, 6 rows: Bedok BDK01, Sembawang SBW01) from the user's pasted table; blanks and the draft four personas are in `agent_generated/bto_projects_review_notes.md`. **The table takes more projects later as extra rows (no code change)**; the proposal's "5 to 8 projects" moved to future work. Street-level matching built: `streets=` on `select_comparables` / `benchmark`, `street_step` in `config/comparables.yaml`, tried first then falls back to the town ladder. Found: Bedok's Bayshore Dr/Rd and Upper East Coast Rd have zero HDB resale rows, so Bedok always falls back; Sembawang candidates (`ADMIRALTY DR`, `ADMIRALTY LINK`) await the user's confirmation. HDB BTO pages returned 503, so no raw copies. `notes_human/existing_tools.md` created at the user's request.
- **Tests:** 38 pass (`.venv/bin/python -m pytest tests -q`).

## In progress
- **Waiting for the user** to verify `bto_projects.csv` (esp. blank `est_completion`, `classification`, assumed floor areas, Sembawang streets) and approve the four personas. Instruction on file: once both are done, proceed to stage 4 in walking-skeleton mode (minimal, pytest as you go, stop only if something breaks or needs a decision, commit at the end of each stage). Stage 4 must also wire the CSV's `nearby_streets` into `benchmark(streets=...)`.
- Nothing else is mid-build. Stage 3 is verified by the user; their stage 2 review answers (ladder, min 30, two neighbours, keep duplicates) are recorded below. Stage 4 has not been started: the grant/loan figures are now in place, but it still needs the November 2026 BTO project data and the four personas.

## Known issues and unverified assumptions
1. Ladder windows, area tolerances and `min_comparables: 30` are my proposed defaults, not sourced facts. At 30 the tight step wins almost everywhere.
2. Ladder, `min_comparables: 30` and keeping duplicates were confirmed by the user on 2026-10-21. Neighbours were cut to at most two per town, chosen as the two geographic candidates with the closest median price per sqm (ratios in the config). Price-trend correlation was tested and rejected as a selector (weak or negative). The geographic candidate pool (`neighbour_candidates`) is from general knowledge and unverified. Some picks are weak fits (e.g. Bukit Timah, Clementi, Bishan have price ratios of 0.86 to 1.31).
3. Tengah has no resale history, so it is benchmarked through Choa Chu Kang and Jurong West (a judgement call, low confidence). Tengah 4-room: all-leases median $535K (n=3,104), lease-matched $593K (n=890).
4. The headline benchmark is lease-unadjusted; the lease-matched one is shown beside it. The 80-year threshold is arbitrary (stage 6 should test it). In older towns the all-leases set mixes old and new flats, so its IQR is wide (Bedok 4-room $520K to $860K) and the gap is large (Toa Payoh 3-room +115%, Bedok 4-room +63%). In Sembawang and Yishun the gap is small (+0% to +14%).
   *Footnote (agreed with the user, 2026-10-21): the wide IQR in mixed old/new towns (e.g. Bedok 4-room $520K to $860K) and the 80-year threshold are accepted as-is for now. If the final model's results turn out too vague, revisit them: adjust `lease_matched_min_years`, tighten the area tolerance, or split the all-leases set by remaining-lease band or flat model.*
4b. The two benchmarks can end up on different ladder steps or towns (e.g. Geylang 5-room: all-leases is tight/high, n=45; lease-matched falls to nearby/low, n=136). Always show each one's own step and confidence.
5. Flagged duplicates are included in comparables, as confirmed by the user (no transaction ID, so they may be real sales).
6. Validation limits in `clean.py` (floor area 20 to 400 sqm, lease at most 99 years) are my choices; they excluded nothing.
7. `api-open.data.gov.sg` bulk download in `src/ingest.py` never completed a valid run; the data came from a manual download. Do not refetch: the source updates daily and the dataset is frozen.
8. **Version control:** local git repository on branch `main`, pushed by the user to a **private** GitHub repo, `origin` = https://github.com/fzulkifli/GLBL-5053-Term-Project (in sync as of commit `ff37e1e`, 2026-10-21). Claude commits locally but does not push; the user pushes (`git push`). Never commit `.env`. Commit at the end of each session once tests pass. GitHub reports the repo as 98.8% HTML only because the saved government pages sit in `raw_materials/`.

## Next steps
1. **Stage 4, household economics.** Grant/loan figures are in `config/assumptions.yaml`. Still needed first: the November 2026 BTO project details and the four demo personas. **The user said (2026-10-21) they will add both tomorrow; do not retry the HDB page or invent personas.** Read what they add, draft `bto_projects.csv` in `agent_generated/` for them to verify, then start stage 4 (see open threads).
2. Then stages 5 to 10 in order, each with a hard stop (see CLAUDE.md).

## Future work (not implemented; added at the user's request 2026-10-21)
- **More BTO projects** (the proposal's old target of 5 to 8): add rows to `bto_projects.csv`.
- **Coordinate-based comparable matching** (OneMap geocoding) instead of town and street-name matching.
- **Control for flat model in the benchmark.** The resale comparables mix flat models (Standard, Improved, New Generation, Model A, Premium Apartment, DBSS, etc.). In older towns like Bedok, the flats with more than 80 years of lease left are mostly newer models, so the gap between the filtered and unfiltered benchmark reflects both lease length and flat type. A later version could filter or group comparables by flat model, or adjust for it, to separate the two effects. Until then every benchmark result carries `BenchmarkPair.note`: "Benchmark does not control for flat model; older towns may mix very different flat types." Also listed in `proposal.md` under out-of-scope future work (the proposal has no separate limitations section).

## Open threads
- **BTO details (partly resolved 2026-10-21):** the user supplied two projects; the HDB pages still return 503. Original note: **Official November 2026 BTO details were missing.** The user says the next sales exercise is November 2026 (source: https://homes.hdb.gov.sg/home/landing, which returned HTTP 503 on 2026-10-20). Blog-reported outline only: 7 projects in 6 towns (Bedok, Geylang, Sembawang, Tengah, Toa Payoh, Yishun). **The user will add the details themselves (said 2026-10-21, due 2026-10-22).** When they do, draft `bto_projects.csv` in `agent_generated/` for them to verify row by row. Needed before stage 4.
- **Remaining grant/loan uncertainties** (details in `grant_verification.md`): the ceiling revision dates are user-provided (announced 23 Aug, effective 24 Aug 2026; HDB's page shows published 22 Aug) and not yet on an official page we saved; the extended-family $24,000 ceiling is **unverified** (Annex A footnote only); lower ceiling ($8,000) for short-lease/2-room Flexi flats; singles ceiling conflict; MyNiceHome is HDB's portal but not an hdb.gov.sg domain; the 2.6% rate moves quarterly. The 3% loan-eligibility floor was removed (no official source found).
- **Four demo personas:** drafted (placeholder figures) in `bto_projects_review_notes.md`, awaiting approval.
- **LLM model and price:** Haiku 4.5 listed at $1/$5 per million tokens on OpenRouter; a newer Haiku 5.5 price from a third-party page is unverified. The user has an OpenRouter key for a gitignored `.env`; Claude has never seen it. Budget: $1 to $3, hard $2 ceiling in code (stage 8).
- **User info that exists only in chat:** the November 2026 launch date and HDB link; data.gov.sg offers a fixed CSV on the dataset page. `notes_human/` was not edited.
- `proposal.md` has not been reviewed by the user; `workflow.md` and other agent files not reviewed in full.

## Housekeeping for the user
- The four useless raw files in `raw_materials/official_grants_2026-10-21/` (two 403 error pages, an empty script shell, an MND page with no answer text) were deleted on 2026-10-21 with the user's one-time permission; this is noted in PROVENANCE.md and is not a standing permission. `mas_new_housing_loans.html` and `cpf_3_questions_housing_loan.html` are valid but unused.
- `pypdf` was installed in `.venv` to read the PDFs; it is not in `requirements.txt` (one-off).

## Where things are
- Code: `src/clean.py`, `comparables.py`, `benchmark.py` (+ `ingest.py`, unused). Tests: `tests/` (37 pass). Run: `.venv/bin/python -m src.clean`, then `.venv/bin/python -m pytest tests -q`.
- Config: `config/comparables.yaml` (ladder, neighbours, lease threshold), `config/assumptions.yaml` (grants, ceilings, loan terms, each with source and status).
- Data: `raw_materials/` (frozen, read-only), `data/processed/resales.csv` (78,158 rows, SHA-256 `15ba0e66...`), `logs/provenance.jsonl`.
- Notes: `agent_generated/` (proposal, workflow, research, cleaning report, grant verification), `PROVENANCE.md` (file register).

## Conventions to keep
- Never edit `notes_human/`. Raw files in `raw_materials/` are add-only. Agent output goes to `agent_generated/` with a provenance header. User reviews live in `review/` as `<name>_review.md` with [bracketed] comments. Update PROVENANCE.md with every file added, moved or derived.
- Explain SHA-256 and other jargon briefly when it comes up; the user is new to some of this.
- Overwrite this file at the end of each session; do not create dated copies.
