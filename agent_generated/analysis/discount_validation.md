# Validation of the 30% BTO discount against HDB's published Nov 2026 prices

AI-generated (Claude Code), 2026-11-09. Derives from `raw_materials/hdb_nov2026_bto_annex_a.pdf` (HDB Annex A, Nov 2026 BTO), transcribed in `hdb_nov2026_4room_prices.csv`, and from the model's current outputs (`python -m src.agent`, benchmark in `src/benchmark.py`). Not reviewed by the user. Arithmetic done in code, shown here rounded.

> **Superseded in part, 2026-11-14.** The Sembawang figures below used a 36-month street window ($565,000). The street step now uses 12 months (user decision; failure log F21), so Sembawang falls back to the 12-month town benchmark of $650,000. The model's Sembawang estimate becomes $455,000, which is **above** every published Sembawang 4-room range. Against that benchmark the HDB midpoints imply a 40% to 43% discount. Bedok is unchanged. "The 30% assumption holds up" no longer holds for Sembawang; the backtest in `fable_plan.md` will test it across launches.

> **Town correction, 2026-11-14 (failure log F22).** Three of the six projects below were in the wrong town. Plantation Dew is in Tengah and Chencharu Acres in Yishun, not Sembawang. Merpati Meadow is in Geylang, not Bedok. The basis for each is in `curated_data/hdb_bto_launch_prices.csv` (`town_basis`). So the "Sembawang" comparison rests on one Sembawang project (Sembawang Anchor) and the "Bedok" comparison on two (Bayshore Sails, Bayshore Oasis). The prices themselves were transcribed correctly. The backtest replaces this one-launch check.

## Why this matters
CLAUDE.md's framing is "BTO prices assumed until HDB publishes them". HDB has now published indicative prices for the Nov 2026 projects, so for the first time the assumed price (benchmark x (1 - 0.30)) can be tested against real figures. This is a check on one launch, not a backtest over earlier launches (see "Not done").

## What HDB published (4-room, excluding grants, 99-year lease)
| Project | Town | Class | BTO range | BTO midpoint | HDB's nearby resale comparables | Resale midpoint | Discount implied by HDB's own figures |
|---|---|---|---|---|---|---|---|
| Sembawang Anchor | Sembawang | Standard | $312k to $428k | $370k | $588,888 to $635,000 (about 93 yrs) | $612k | 39.5% |
| Plantation Dew | Sembawang | Standard | $339k to $445k | $392k | $570,888 to $705,888 (about 91 yrs) | $638k | 38.6% |
| Chencharu Acres | Sembawang | Standard | $353k to $428k | $390.5k | $548,000 to $660,000 (about 90 yrs) | $604k | 35.3% |
| Bayshore Sails | Bedok | Plus | $580k to $758k | $669k | $905,000 to $985,000 (about 82 yrs) | $945k | 29.2% |
| Bayshore Oasis | Bedok | Plus | $559k to $786k | $672.5k | $905,000 to $985,000 (about 82 yrs) | $945k | 28.8% |
| Merpati Meadow | Bedok | Plus | $545k to $726k | $635.5k | $920,000 to $1,100,000 (about 92 yrs) | $1,010k | 37.1% |

## How the model compares
| | Model BTO estimate | Inside every HDB range for that town? | Above the HDB midpoints by | Discount implied by HDB midpoints against the model's own benchmark |
|---|---|---|---|---|
| Sembawang 4-room | $395,500 (benchmark $565,000, street step, n=38, medium confidence) | Yes (all 3) | 0.9% to 6.9% | 30.6% to 34.5% |
| Bedok 4-room | $689,811 (benchmark $985,444, street step, n=52, medium confidence) | Yes (all 3) | 2.6% to 8.5% | 31.8% to 35.5% |

## Reading
- The 30% assumption holds up at this launch. The model's estimates sit inside every published range, and the real discount against the model's own benchmark is about 31% to 36%, so the assumption is slightly conservative: the model overstates BTO prices by roughly 1% to 9% relative to range midpoints.
- HDB's own comparison gives a wider spread (29% to 40%), driven by which resale flats HDB picks. The Bedok Plus projects show the smallest discount (29%), the Sembawang Standard projects the largest (35% to 40%).
- The resale side agrees: the model's lease-matched resale benchmark for Sembawang 4-room is $650,000, close to HDB's comparables ($548k to $706k). For Bedok the model's lease-matched resale benchmark is $928,000, inside HDB's $905k to $1.1m comparables.

## Caveats
- **One launch, two towns, six projects.** This shows consistency, not that 30% is right in general. Plus and Prime projects carry a subsidy clawback on resale, and prices vary with floor, block and view; the Bedok ranges are wide (the high end is 31% to 41% above the low end).
- **Midpoint is not the mean price.** HDB gives ranges, not the distribution of units, so the midpoint can be off.
- **HDB chooses its comparables** ("nearby", about 82 to 93 years remaining lease) and these are asking-style round prices (for example $588,888). They may be selected to show a large saving, so I treat the discount from HDB's comparables as an upper-leaning figure and the comparison with the model's own benchmark as the more independent one.
- **Project mapping is inferred.** `bto_projects.csv` lists "Bedok" and "Sembawang" without project names. By unit counts, BDK01 matches Bayshore Oasis (2-room 350 vs 347, 4-room 510 vs 508) and SBW01 matches Sembawang Anchor (2-room 330 vs 333, 3-room 100 vs 96, 4-room 460 vs 464, 5-room 420 vs 417). The counts differ slightly, so the match is not exact. I have not changed the table. Please confirm.
- The annex states estimated waiting times (Sembawang Anchor 34 months, Bayshore Oasis 38 months) against the 42-month assumption, and states classifications (Anchor Standard, Oasis Plus); these fill blank fields in `bto_projects.csv` but I have not written them in.

## Not done
- A backtest on earlier launches (using only resale data from before each launch). Annexes for Jun 2026, Jul 2025 and Feb 2024 exist on hdb.gov.sg and fit the 36-month resale window. This needs an "as of" date in the benchmark.
- Replacing the assumed price with HDB's published range in the tool. That changes the project's framing and is a decision for the user.
- The MND written answer on average BTO discounts (Nov 2022) could not be retrieved in text; not used.
