# BTO projects (draft) and demo personas: review notes

> **Provenance:** AI-generated (Claude Code), 2026-10-21. Derives from the table the user pasted on 2026-10-21 (HDB November 2026 launch, two projects) and from `data/processed/resales.csv`. The only AI-added column is `floor_area_sqm_assumed`. Nothing here is verified yet. Copy to `review/` to comment.

## 1. `bto_projects.csv`: what to verify
Six rows, copied from your table: 2 projects (BDK01, SBW01) x flat types. One row per project x flat type, `flat_type` in resale labels (2-room Flexi = `2 ROOM`, `flexi=yes`). No price fields (HDB has not published prices). More projects later = more rows; no code change.

**Blank fields (not guessed):**
| Field | Blank for |
|---|---|
| `nearby_streets` | SBW01, all rows (see candidates below) |
| `nearest_mrt` | SBW01, all rows |
| `classification` (Standard / Plus / Prime) | all 6 rows |
| `est_completion` | all 6 rows. **Needed for stage 4/5 (waiting time)**: please add, or tell me the assumption to use (e.g. launch + 4 years) |

**Assumption, not an HDB figure:** `floor_area_sqm_assumed` = 2 ROOM 45, 3 ROOM 65, 4 ROOM 93, 5 ROOM 110 sqm, typical BTO sizes from my general knowledge. 2-room Flexi comes in 36 and 45 sqm; I chose 45. Please confirm or correct per row. It drives the area filter (+-10% / +-15%) in comparable selection.

**HDB pages could not be fetched.** Both detail URLs returned HTTP 503 (maintenance) on 2026-10-21, as the landing page did on 2026-10-20. Nothing saved to `raw_materials/`; the rows rely on your verification. Retry later if you want unmodified copies registered.

## 2. Street-level matching (built, 38 tests pass)
If `nearby_streets` is filled, a `street` step runs first (same town, those exact street names, last 36 months, area +-15%, needs >= 30 sales), else the normal town ladder runs. Parameters: `street_step` in `config/comparables.yaml` (proposed defaults; its confidence label "medium" is my choice). Not wired to read the CSV yet; that is stage 4.

**Bedok: the street names do not match the resale data.** `BAYSHORE DR`, `BAYSHORE RD` and `UPPER EAST COAST RD` have **zero** HDB resale rows in Bedok, in the 36-month data and in the full 2017+ raw file. Spelling (DR/RD) is fine, but there is simply no HDB resale stock on them. Result: the street step finds 0 and falls back to the town ladder (Bedok 4-room: tight step, n=421). So for Bedok the street list currently changes nothing. Bedok streets that do exist in the data use abbreviations such as `BEDOK NTH RD`, `BEDOK STH AVE 1`, `CHAI CHEE RD`, `NEW UPP CHANGI RD`, `BEDOK RESERVOIR RD`. I have not added any; the Bayshore area is not covered by them as far as I can tell. Your call: keep the Bayshore streets (harmless), or name existing Bedok streets you consider comparable.

**Sembawang candidates for you to confirm (not added).** No resale rows say "Admiralty Lane". Streets in the data with "Admiralty" in the name (from the data, not geography):
- `ADMIRALTY DR` (283 sales in the 36-month data)
- `ADMIRALTY LINK` (167)
Other Sembawang streets exist (`CANBERRA ST/CRES/RD`, `SEMBAWANG CRES/DR`, `MONTREAL DR/LINK`, `WELLINGTON CIRCLE`) but I cannot tell from the data which are near Admiralty Lane; I would not include them without your local knowledge. With the two Admiralty streets, Sembawang 4-room gets 191 comparables at the `street` step (2-room: 0 at street, falls back to the ladder, n=70).

## 3. Draft personas (from the proposal's four examples) for your approval
All figures are placeholders I invented for the demo, not data. Incomes are gross monthly household income. Grant and ceiling rules come from `config/assumptions.yaml`; I have not run them.

| # | Name | Household | Income / month | Savings (cash + CPF OA) | Flat wanted | Constraint | Region preference | Tests |
|---|---|---|---|---|---|---|---|---|
| P1 | Low-income first-timers | Married couple, first-timers, no children | $5,000 | $40,000 | 2 ROOM Flexi or 4 ROOM | Needs max grants; tight budget | Sembawang or Bedok, no strong preference | EHG at the high end of the band; affordability bites |
| P2 | Mid-income couple | Married couple, first-timers, planning a child | $10,000 | $150,000 | 4 ROOM | Moderate | Prefers Bedok (east) | Mid EHG; both options affordable, so region and wait decide |
| P3 | High income above EHG cap | Married couple + 1 child | $15,500 (just under the $16,000 ceiling) | $350,000 | 5 ROOM | None | Prefers Bedok | No EHG; "Buy resale now" competes strongly |
| P4 | Long-wait constraint | Married couple + 1 child, living with in-laws | $8,000 | $120,000 | 3 ROOM or 4 ROOM | Must move within ~3 years | Sembawang | Waiting time dominates; project with later completion drops |

Questions: (a) are these the right incomes and savings? (b) should any persona be a single or second-timer? I kept all as first-time married couples, the simplest case. (c) P4's "3 years" is the wait limit; confirm.

## 4. Update 2026-10-21 (after your reply)
`nearby_streets` filled: BDK01 = `BEDOK STH RD;UPPER EAST COAST RD` (your "Bedok South Rd" is spelled `BEDOK STH RD` in the resale data; I dropped the Bayshore streets, which have no sales); SBW01 = `ADMIRALTY DR;ADMIRALTY LINK`. `UPPER EAST COAST RD` still has zero resale rows, so only Bedok South Rd does any work there.

Which step each row uses now (all-leases / lease-matched; n):
| Row | all-leases | lease-matched |
|---|---|---|
| Bedok 2 ROOM | recent+ (41) | nearby (42), street found 0 |
| Bedok 4 ROOM | street (115) | street (52) |
| Sembawang 2 ROOM | tight (64) | tight (64) |
| Sembawang 3 ROOM | tight (94) | tight (94) |
| Sembawang 4 ROOM | street (191) | street (38) |
| Sembawang 5 ROOM | street (181) | tight (58) |
Street matching only helps 4 ROOM (and Sembawang 5 ROOM all-leases); the other rows fall back to the town ladder.

## 5. Update 2026-10-21 (second reply)
- 2 ROOM `floor_area_sqm_assumed` is now 41 (was 45).
- `est_completion` stays blank in the CSV (HDB has not published it). Stage 4 fills it as launch + **42 months** (2030-05), the build time you set (`config/assumptions.yaml`, status user-provided). My search-based draft was 48 months; basis was summaries of MND written answers I could not read directly (2017-21 key collections median 44 months; 2022-23 launches 4-4.5 years). Our resale data cannot give this: it has no launch dates.
- Personas trimmed to two (`config/personas.yaml`); section 3's four-persona table is superseded.
