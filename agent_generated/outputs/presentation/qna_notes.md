# Q&A notes for the presentation

> **Provenance:** AI-generated (Claude Code, Claude Opus 5.5), 2026-12-01, at the user's request: the content once planned as extra slides (pipeline, 3D map, results, validation, evaluation, limitations), written as answers to questions that may come up in the Q&A. Every figure is copied from a file in this repo, named after each answer. Nothing here was run anew except the LLM spend total (read from `logs/llm_usage.jsonl`). For the presenter only; not a public document.

**One-line framing (use it whenever you are unsure):** market benchmark plus household fit, with BTO prices assumed until HDB publishes them. The tool does not give a "true value" of a flat, and the AI never calculates.

Diagram to show if someone asks how it works: `agent_generated/diagrams/tool_overview.png`.

---

## 1. How it works

**Q: Walk me through what happens when I enter my details.**
Six fixed steps, no AI involved:
1. **Comparables:** recent resale sales of the same flat type. It tries the project's own streets first, then the whole town, then two neighbouring towns, and needs at least 30 sales.
2. **Benchmark:** the median of those sales. It's shown two ways: all leases, and "lease-matched", meaning more than 80 years left, the closer match to a new 99-year flat.
3. **BTO price:** the lease-matched benchmark less 38%.
4. **Household economics:** grants, HDB loan (75% loan-to-value, 2.6%, 25 years, repayment capped at 30% of income), cash needed, monthly payment and move-in time.
5. **Scoring:** must-haves first (affordable, within the time limit, enough lease left), then a weighted score on money, waiting time and region.
6. **Sensitivity:** changes one assumption at a time and reports where the top option flips.

*Source: `config/comparables.yaml`, `config/assumptions.yaml`, `config/scoring.yaml`.*

**Q: What options does it compare?**
- Each November 2026 BTO project: Bayshore Oasis (Bedok) and Sembawang Anchor.
- Three "Buy resale now" rows in the household's preferred town:
  - flats with more than 80 years of lease left
  - all flats, including older ones
  - the closest-priced town elsewhere

**Q: Where does the data come from?**
- **Resale prices:** HDB resale prices from data.gov.sg. 243,176 sales since 2017, frozen on 20 Oct 2026 for reproducibility; the last 36 months (78,158 sales) are used. *Source: `agent_generated/outputs/cleaning_report.md`.*
- **BTO projects:** entered by hand from HDB's launch pages.
- **Past launch prices:** transcribed from HDB's annexes, seven launches from Oct 2024 to Nov 2026.
- **Grants and loan rules:** in one config file, each with a source and date.

**Q: Why 38%? Isn't that arbitrary?**
- It's calibrated, not guessed. For seven past launches, the tool rebuilt the benchmark as it would have looked the month before launch, then compared it with HDB's published prices.
- The median discount for Standard 4-room flats was 37.6% (middle half 32.9% to 41.0%), so the app uses 38% and shows a 33% to 41% band.
- *Source: `agent_generated/outputs/backtest_report.md`.*

**Q: What does the AI actually do?**
- Claude Haiku 4.5 (via OpenRouter, temperature 0) can call only three registered tools: rank the options, explain one option, and the sensitivity analysis. It writes a plain-English explanation of what they return.
- A guardrail checks every number in its answer against the tool output, and answers with an unsupported number carry a warning.
- Responses are cached, and spend is capped at $2 in code. Total spend for the whole project is about $0.58.
- *Source: `src/agent.py`, `src/guardrails.py`, `config/llm.yaml`.*

**Q: Why not just use ChatGPT or Claude directly?**
That's the comparison on slide 4. A plain chatbot has no data and asks five questions back. The evaluation (section 4 below) also shows plain chatbots recommending options the household can't afford.

---

## 2. Results for the demo households

Both demo households (illustrative, not real people) have $6,000 a month of income, $80,000 in savings, and want a 4-room flat.

**Q: What does it recommend for P1 (wants a BTO in Sembawang, at least 95 years of lease)?**
- **Recommendation:** Sembawang Anchor BTO, the only option that meets every must-have.
- **Figures:** estimated price $403,000 (band $383,500 to $435,500), cash needed $50,750, monthly payment $1,371, keys in about 34 months.
- **Comparables:** benchmark from 236 Sembawang resale sales.
- **Robustness:**
  - The result holds for any weights, build time, loan rate or lease threshold.
  - It changes only if the discount falls below 20%, savings fall below about $55,000, or the minimum lease is 90 years or less.
- *Source: `scripts/stress_test.py` S1, `agent_generated/outputs/sensitivity_report.md`.*

**Q: And P2 (budget-focused, Bedok, no lease minimum)?**
- **Recommendation:** buying an older Bedok resale flat now ($575,944, cash needed $49,179, median lease left 59 years).
- **Why not the BTOs:** the Bedok BTO needs $164,211 in cash, more than the $80,000 in savings.
- **Robustness:** the result flips to the Sembawang BTO if the loan rate rises above about 3.4%, or if affordability gets more than about 0.88 of the weight.
- *Source: same.*

**Q: Did you pick 95 years for P1 to make the BTO win?**
- Yes, and I'm saying so openly. At a more usual 80-year minimum, the older Sembawang resale flat ranks first (0.617 against 0.518 for the BTO).
- 95 was set after seeing that, so it's a stated preference for a long lease, not a neutral default. The sensitivity table shows the flip at 90 years.
- *Source: HANDOVER "Key decisions", failure log F8.*

---

## 3. Validation

**Q: How do you know the BTO price estimate is any good?**
- **Test:** leave one launch out. For each of the seven launches, the discount was calibrated on the other six only, then used to price the held-out launch.
- **Result:** the estimate fell inside HDB's published price range in **47 of 54** 4-room rows, with a mean absolute error of 7.0% against the range midpoint.
- **November 2026 held out:** 6 of 6 inside, with a mean absolute error of 7.4%.
- **Caveat:** HDB's ranges are wide (about 29% of the midpoint), so "inside the range" is a lenient test. The 7% error is the stricter figure.
- *Source: `agent_generated/outputs/backtest_report.md` Table F.*

**Q: Why not compare with HDB's November 2026 prices directly in the app?**
November 2026 is one of the seven calibration launches, so a direct comparison would be in-sample. The held-out result above is the honest version.

**Q: Do Plus and Prime projects get bigger discounts?**
- No, at least not against this benchmark. Plus (35.3%) and Prime (32.6%) sit slightly below Standard (37.6%), and HDB's own comparables show the same order.
- So the tool uses one discount for all classes.
- *Source: backtest Table B and D; failure log F23.*

**Q: Did you stress-test it?**
- Yes: 17 scenarios (very high or low income, zero savings, a town with no resale history, extreme discounts, and so on).
- Two defects were found and fixed; the rest passed or are listed as limitations.
- There are 126 automated tests.
- *Source: `agent_generated/analysis/stress_test_2026-11.md`.*

---

## 4. Evaluation of the AI

**Q: How did you test the AI part?**
- **Models:** Haiku 4.5, Haiku 5.5 and Sonnet 5.5.
- **Conditions:** a plain LLM given the household facts but no tools, against the tool agent.
- **Runs:** two households, five runs each, temperature 0.7.
- **Scoring:** answers were compared with the deterministic ranking; no LLM grades another LLM.
- *Source: `agent_generated/outputs/evaluation_report.md`, `agent_generated/analysis/evaluation_findings.md`.*

**Q: What did you find?**
- **Plain LLM:** named an option that fails the household's must-haves in 100% (Haiku 4.5), 30% (Haiku 5.5) and 50% (Sonnet 5.5) of runs. Example: Sonnet recommended the Bedok BTO to P2, which needs far more cash than P2 has.
- **Tool agent:** named the tool's top option in **60 of 60** runs, with every figure grounded, for all three models.
- **Bigger models:** they help the plain baseline but don't fix it. The tools matter more than model size, and cost less.
- **Ranking stability:** across 500 random weight settings, P1's top option never changed; P2's changed in 7 of 500.

**Q: Does the guardrail actually work?**
- It caught one real invented figure in an early live run ("$30,821 remaining savings"), and a test replays that answer.
- In the 30 evaluation runs that used it, no model invented a number, so it never fired. The evaluation therefore doesn't show it doing work. That's a limitation, not a success claim.
- *Source: failure log F1, F19.*

---

## 5. The 3D map

**Q: What does the 3D map show?**
- Each BTO site, the HDB blocks around it, and every resale block whose sales set its price, drawn in 3D.
- **Data:** HDB building footprints and property information, MRT station exits, and URA Master Plan 2019 land use for the site outline, all from data.gov.sg.
- Building heights assume 3 m per storey. It's for display only and doesn't feed any calculation.
- *Source: `config/map3d.yaml`.*

**Q: Why are the blocks setting the Sembawang price so far from the site?**
- The BTO price uses lease-matched sales (more than 80 years left).
- The blocks next to the site were built from 1999 to 2004 and have about 73 to 79 years left, so they're filtered out. Sembawang's own streets had only 12 long-lease sales, under the 30 needed, so the tool widened to the town. That gives 236 sales, mostly 2015 to 2020 blocks around Canberra, about 2 km away.
- **Why that is reasonable:** within a town, lease moves price more than location. Sembawang 4-room flats with 70 to 80 years left sell at $5,778/sqm, against $7,183/sqm for 90+ years.
- **The limit:** price differences within the town carry into the estimate.
- *Source: `agent_generated/analysis/benchmark_location_observation.md`.*

**Q: Why not just use distance?**
- The resale data has street names but no coordinates. Geocoding about 243,000 sales was out of scope for four weeks, solo.
- Street names stand in for distance when there are enough sales. Distance-based comparables with a lease adjustment are future work.

---

## 6. Limitations (say these before someone else does)

**Method**
- **BTO prices are assumptions** until HDB publishes them; one discount is used for all classes and towns.
- **Comparables are chosen by street, town and lease, not distance.** The discount corrects location bias only on average, not per project.
- **Bayshore Oasis is probably priced a little high.** Its BTO price comes from street-level sales ($985,444), while the 38% discount was calibrated on town-level prices (Bedok town $928,000).
- **The "Buy resale now" row always sits in the preferred town**, so it always scores full marks on region, which tilts toward resale (failure log F9).
- **The lease must-have uses each option's median lease**, not each flat's.
- **Sensitivity changes one assumption at a time;** joint changes aren't explored.
- **Floor areas for BTO flats are assumed** (4-room 93 sqm), not HDB figures.

**Data and scope**
- **Only two BTO projects** (the November 2026 launch). The original plan was five to eight.
- **The Bayshore Oasis site outline on the map is unconfirmed;** no public site plan was found.
- **Grant, ceiling and loan figures** come from one config file with sources, but some conflict across sources, and the 2.6% rate moves quarterly.
- **Not covered:** singles, second-timers, bank loans, commute, amenities, value at MOP, and "wait for the next launch".
- **The two households are illustrative,** not representative users.

**AI evaluation**
- The samples are small (10 answers per row), with only two households.
- Reasons aren't scored, only numbers and which option is named.
- The guardrail never fired in the evaluation (section 4).

**Your own note**
- `notes_human/existing_tools.md` lists two things no HDB tool does: valuing an upcoming BTO before prices are published, and estimating value at MOP. This tool only partly does the first (it assumes a price from a calibrated discount) and doesn't do the second. Don't claim either as a feature.

---

## 7. What's next (future work)
- Distance-based comparables with a lease adjustment.
- A selectable town for the resale option.
- Value at MOP and "wait for the next launch".
- Commute and amenities.
- A free-text question box, after adversarial testing.
- More households and projects, and a critic agent.
