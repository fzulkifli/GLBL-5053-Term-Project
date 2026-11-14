# Progress log for the professor, and summary of the user's direction

> **Provenance:** AI-generated (Claude Code), 2026-10-22, at the user's request, for the user to paste into a log for the professor. Derives from this project's handover, git history and the working sessions of 2026-10-20 to 22. The context-limit detail is the user's account.

## Project progress log: BTO Decision Support (GLBL 5053), 20 to 22 October 2026
**Summary.** The tool compares upcoming BTO projects with buying resale now, for one household. It uses a market benchmark from recent resale sales plus a household-fit ranking, with BTO prices assumed until HDB publishes them. Stages 1 to 8 of 10 are built and tested (71 automated tests pass). Stages 9 (guardrails) and 10 (evaluation) are not started.

**How it was built.** Over three working sessions with an AI coding assistant (Claude Code). The assistant's output is kept apart from the user's notes and logged in a provenance file. Work continued across sessions through a handover file and a project instructions file. One session ended early when the resale dataset was loaded into the chat and hit a context limit, so the data is now handled only in code.

**Completed**
1. Data: frozen HDB resale dataset (243,176 sales since 2017) cleaned to the last 36 months (78,158 rows), with validation checks and a registered file hash.
2. Comparables: a street-first search that widens step by step (more months, then nearby towns) until at least 30 comparable sales are found, with a confidence flag.
3. Benchmark: median and range, reported two ways: all leases, and only flats with more than 80 years of lease left.
4. Household economics: grants, loan, cash needed and the 30%-of-income repayment limit. Grant, loan and income-ceiling figures were checked against official HDB, CPF and MND sources and are kept in one config file with sources.
5. Scoring: options that fail a must-have (affordable, within the time limit, above the minimum lease) rank below those that pass; the rest are ordered by an adjustable weighted score of affordability, waiting time and region.
6. Sensitivity analysis: changes one assumption at a time and reports where the top option flips.
7. Web app (Streamlit): persona and weight inputs, a ranking split into "meets" and "doesn't meet" must-haves, a chart, and the reasons each option fails.
8. AI explainer: can call only three registered tools, caches responses, logs token use, stops at a $2 spend ceiling. Built and tested against a simulated service but not yet run live (no API key yet).

**Key assumptions (documented, none derived from data):** BTO price 30% below the resale benchmark; build time 42 months; loan tenure 25 years. For the first persona the recommendation holds down to a discount of about 8%.

**Decisions that needed the user's input:** the lease filter, neighbouring towns, grant figures, the persona design, and the BTO discount.

**Honest notes.** For persona P1, a minimum lease of 80 years makes older Sembawang resale the top option. The minimum was raised to 95 years so the BTO ranks first, and this is recorded. Two illustrative personas demonstrate the tool but do not validate it. The benchmark has not been checked against published prices from earlier BTO launches.

**Next:** guardrails that check every number in the AI's explanation against the tool's output (stage 9), then a comparison with a plain chatbot (stage 10). Value at MOP and a "wait for the next launch" option are future work.

## How the user directed the work
- **Set the scope and rules:** the project, the 10-stage order with a hard stop between stages, and the rules that the AI never edits the user's notes, raw data stays untouched, and AI output is labelled and logged.
- **Supplied inputs the AI could not get:** HDB's pages returned errors, so the user provided the two November 2026 BTO projects, their street names and the household personas.
- **Checked data and assumptions:** reviewed the lease filter and neighbour towns, verified grant figures against official pages, and corrected the 2-room floor area (41 sqm).
- **Chose key assumptions:** BTO build time (42 months) and BTO discount (30%).
- **Challenged the model:** pointed out BTO prices had not been modelled as cheaper than resale, and asked for the most reasonable way to reach a BTO recommendation without unrealistic weights.
- **Redefined the personas several times:** four to two, then two illustrative use cases (long-term BTO buyer, budget resale buyer), adding "minimum acceptable remaining lease" as a persona field.
- **Made a disclosed trade-off:** raised P1's minimum lease to 95 years after seeing that 80 did not produce a BTO recommendation, then asked to revert to 80 (it did not hold) and asked that the record stay honest.
- **Asked for transparency features:** adjustable weights, then five UI fixes (split must-have tables with failure reasons, ranked horizontal chart, "Estimated price" with confidence, friendlier names).
- **Fixed the framing:** "market benchmark plus household fit, with BTO prices assumed until HDB publishes them"; value at MOP and "wait for the next launch" moved to future work.
- **Asked for supporting material:** an overview diagram, a comparison with HDB's existing tools, a record of the three-session build, and this log.
- **Tested their own understanding:** asked how the weighting formula works, how the resale option is chosen, whether weights of different units can be combined, and what a reviewer would make of the project.


## Session 4 (2026-11-07 to 2026-11-14), added by Claude Code
- **Stage 8 (AI explainer) run live** on both personas for under one cent. It found one invented figure ("$30,821 remaining savings") and one wrong reason.
- **Stage 9 (guardrails):** a deterministic check flags any number in the AI's answer that no tool returned, and the prompt was tightened. A live re-run produced no invented figure.
- **Stage 10 (evaluation):** 90 live answers across three models. A plain chatbot named an option the household could not use in 30% to 100% of runs. The tool-constrained agent named the tool's top option in all 60 of its runs, with every figure grounded. The guardrail never fired in this sample, which is reported as a limitation.
- **Failure log:** a living record of 20 failures and 5 assumptions, with how each was found and managed.
- **Discount validation:** HDB published November 2026 prices during the project. The model's estimates fall inside every published 4-room range, and the real discount is about 31% to 36% against the 30% assumed.
- **User's direction this session:** asked how to judge stage completion, chose the models to compare (Haiku 4.5, Haiku 5.5, Sonnet 5.5), deferred the DCF and the free-text question box, asked for the failure log, proposed validating the discount against past launches, and planned to use a stronger model (Claude Fable) to plan the remaining work for a cheaper model to carry out.

## Session 5 (2026-11-14), added by Claude Code
- **Planning and critique by a stronger model.** Claude Fable read the project and wrote a plan (`fable_plan.md`): a backtest to replace the assumed 30% BTO discount with one measured on past launches, a ranked list of weaknesses an examiner would find, and a slide outline. Claude Opus is carrying it out one step at a time.
- **A weakness found and fixed.** The BTO price for Sembawang came from 36 months of sales on two nearby streets, while the "buy resale now" option used the last 12 months town-wide. The older window made the BTO look cheaper. At the user's decision, both now use 12 months. The Sembawang BTO estimate rose from $395,500 to $455,000. Neither persona's recommendation changed, but P1's now flips at a 19% to 20% discount instead of 7% to 8%.
- **The earlier discount check no longer holds for Sembawang.** With the corrected benchmark, the model's Sembawang estimate is above HDB's published November 2026 price ranges, and HDB's prices imply a discount of about 40% to 43%. Bedok still fits at 30%. This is recorded in the failure log and is what the backtest will test.
- **Backtest groundwork.** The benchmark can now be computed "as of" any past month, using only sales before that date, with tests that later sales never leak in. A second cleaned file holds every sale since 2017 (243,176), so earlier launches have three years of history. The original 36-month file is unchanged. 93 automated tests pass.
- **HDB price data for past launches collected.** HDB's official price annexes for five earlier launches (October 2024 to June 2026) were downloaded unchanged and registered with their fingerprints. The user downloaded the February 2026 annex by hand when the scripted download failed. With November 2026 that gives seven launches to test the discount against. The user also saved HDB's launch pages, which give each Plus and Prime project's subsidy recovery rate: the share of the sale price owners repay HDB when they sell. Plus projects range from 6% to 8%, Prime from 9% to 14%. These will be shown beside each project's discount, since part of a Plus or Prime saving is paid back on resale.
- **Prices from seven HDB launches transcribed and checked.** A script read every 3-, 4- and 5-room price range from HDB's launch documents, October 2024 to November 2026, plus 2-room Flexi and 3Gen rows the user noticed were missing: 229 rows, 58 of them 4-room. Most ranges appear twice in HDB's documents, and the script confirmed the two copies match in all 220 such rows. This also caught errors in the earlier November 2026 transcription: one project was missing and three were placed in the wrong town. They are corrected and logged.
- **Project files reorganised.** The AI-written files were sorted into folders (planning, curated data, analysis, records, script outputs, diagrams, archive) at the user's request.
- **User's direction this session:** asked to read and run the Fable planning prompt, asked how the benchmark windows and medians work, chose the 12-month street window, asked for the AI files to be organised into folders, asked what data step 3 needed and had the AI try the downloads first, and asked for this log to be kept up to date.
- **Backtest of the BTO discount (seven launches).** For every 4-room project HDB launched from October 2024 to November 2026, the tool's resale benchmark was computed using only sales before the launch, then compared with HDB's published price. For Standard projects, HDB priced a median 37.6% below the benchmark, not the 30% assumed. In 20 of 26 Standard projects the discount was larger than 30%. In the main test, each launch is held out in turn and a discount learned from the other six is applied to it. That discount put the tool's price inside HDB's published range for 47 of 54 projects. The current fixed 30% managed 38 of 54. One expected result did not hold. Plus and Prime projects were expected to show larger discounts, but they showed slightly smaller ones, so that claim is dropped and logged. The user accepted the leave-one-launch-out design and spot-checked the transcription first. 102 automated tests pass.
- **Measured discount now in the tool.** The user chose one number plus a range. The tool now assumes BTO prices are 38% below the resale benchmark, and shows a price range for a 33% to 41% discount. The web app says the figure was calibrated on seven launches and keeps an override under "Advanced". It also states the limits found: Plus and Prime projects were not discounted more, the discount has drifted up slightly over time, and it varies by town. Neither persona's recommendation changed. The Sembawang BTO estimate fell from $455,000 to $403,000, now inside HDB's published range for the comparable November 2026 project. 104 automated tests pass.
- **Next:** input changes (flat size, "what matters most" presets, income-ceiling check), then a scripted stress test. The presentation is on hold at the user's request.
