# Stress test S1 to S17 (follow-up step 6)

> **Provenance:** AI-generated (Claude Code, Claude Opus 5.5), 2026-11-14. Scenarios from `agent_generated/planning/fable_followup.md` section 5. Observed results from `python -m scripts.stress_test`, which calls the same functions the app uses (`evaluate_persona`, `score_options`) plus Streamlit's AppTest for S16 and S17. Tool state: discount 0.38 (band 0.33 to 0.41), after follow-up steps 4 and 5. No LLM calls. Verdicts written by hand.

Verdicts: **pass** behaves as expected; **partial** works but falls short of the expected answer; **defect** wrong or misleading (fixed if under 20 minutes).

| # | Scenario | Observed | Expected (Fable) | Verdict |
|---|---|---|---|---|
| S1 | P1 defaults | Sembawang BTO first, $403,000 (band $383,500 to $435,500), cash $50,750; banner "The only option that meets your must-haves" | BTO first, "only option" wording (Fable's $63,750 was at the old discount) | pass |
| S2 | P2 defaults | Older Bedok resale first ($575,944, cash $49,179, median lease 59 years); the 80+-year Bedok resale fails with cash $401,235 | Same, plus a CPF lease-coverage warning on the 59-year lease | partial: warning not built (needs a sourced CPF rule; asked the user) |
| S3 | Income $17,000, savings $200k | No option passes. BTO rows: "not eligible for a new flat at this income (ceiling $16,000/month)". Resale rows: "bank loan needed, not modelled" | Same | pass (new in step 5) |
| S4 | Income $1,500, savings $20k, 2-room Flexi, Sembawang | EHG $120,000; Sembawang 2-room BTO $234,360 passes, cash $15,169 (above 5% of price); no negative cash. 95% rule not triggered (EHG is 51% of price) | EHG $120k, upfront never below 5%, no negative figure | pass. The 95% clamp is covered by a unit test; no real scenario triggers it at today's prices |
| S5 | Savings $0 | "No option meets all of this household's must-haves"; every row shows its cash needed ($50,750 to $164,211), which is the break-even savings | Break-even savings per option | pass (the "Cash needed" column is the break-even figure; not labelled as such) |
| S6 | Savings $1,000,000, no lease minimum | All four pass; Sembawang resale now first (0.785), BTO third | Resale-now in the preferred town wins on waiting and region | pass; shows the region tilt (F9) and that affordability saturates |
| S7 | Preferred town Tengah | Model: Tengah resale rows priced from neighbours, confidence low, step "nearby". **App: Tengah was not in the town list** (list came from resale data) | Resale row low confidence, based on Choa Chu Kang and Jurong West | **defect, fixed**: town list now includes Tengah; test added |
| S8 | Bedok, minimum lease 95, savings $80k | Only Sembawang BTO passes (region score 0); both Bedok resale rows fail the lease, Bedok BTO fails cash | Same, "only option" wording | partial: wording correct, but nothing says the only passing option is outside the preferred town |
| S9 | 3-room, Sembawang | SBW01 3-room $322,400; both Sembawang resale rows $520,000 with cash $0 (grants $130k plus loan cover it); no Bedok 3-room row | 3-room priced, no Bedok row, CPF Housing Grant $80k | pass. Both resale rows identical: Sembawang's 3-room resale flats all have 80+ years left |
| S10 | 5-room, Bedok | Only SBW01 5-room ($496,930) passes; resale grants $100,000 (EHG $50k + CPF Housing Grant $50k) | CPF Housing Grant $50k for 5-room | pass |
| S11 | Must move within 12 months | All BTO rows fail: "waits 42 months, over the 12-month limit"; no option passes for P1 | Clear reason | pass |
| S12 | Region weight 1, others 0 | P1: only the BTO passes. P2: Bedok resale first; Bedok BTO also scores 1.0 on region but fails cash | Resale-now first among passers | pass; F9 visible (resale row always in the preferred town) |
| S13 | Affordability weight 1 (P2) | Sembawang BTO 0.302 ahead of Bedok resale 0.193 | Ordered by cash and repayment headroom | pass |
| S14 | Discount 0% and 60% | 0%: BTO at benchmark, no CPF Housing Grant, cash $203,235, fails; 60%: both BTOs pass. **The price band column stayed at the calibrated 33% to 41% band**, so at 0% or 60% the price sat outside its own band | 0% looks worse than resale; 60% all BTO pass | **defect, fixed**: column now named "Price band (33% to 41% discount)", so it reads as the calibrated range, not the override |
| S15 | Build time 72 months | BTO still passes, waiting score 0, total 0.421 | Passes must-haves, waiting score 0 | pass |
| S16 | "Explain" with no API key | Not testable from the script (a `.env` key exists here, so the button shows). Covered by `tests/test_app.py::test_no_key_shows_notice_not_button` (monkeypatched, passes) | Clear message, no traceback | pass (unit test) |
| S17 | Change income, switch persona, switch back | P1 income +100 -> 6,100; P2 shows its own 6,000; back on P1 shows 6,000; no exception | No value sticks from the other persona | pass. Note: an edit is dropped when you switch persona and back (Streamlit forgets widgets that were not shown) |

## Defects and gaps

| Item | Status |
|---|---|
| S7 Tengah not selectable in the app | Fixed 2026-11-14 (town list includes the `neighbours` keys); test added |
| S14 price band looked wrong under a discount override | Fixed 2026-11-14 (column label names the calibrated discount range) |
| S2 no CPF lease-coverage warning for short leases | Open; needs the CPF rule verified on an official page (user decision pending) |
| S8 no note that the only passing option is in another town | Open; limitation (about 20 to 30 min to add a note) |
| S5 "Cash needed" not labelled as the savings needed to pass | Open, cosmetic |
| S4 95% grant rule never triggers at today's prices | Not a defect; unit-tested |
| App-only renames: the AI explainer still uses internal names ("older / all leases") while the table says "including older flats" | Open, cosmetic; noted in HANDOVER |

These items go to the failure log when the user asks for a log update.
