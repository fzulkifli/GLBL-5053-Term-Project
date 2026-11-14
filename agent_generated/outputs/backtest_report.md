# Discount backtest: seven HDB launches, Oct 2024 to Nov 2026

> **Provenance:** AI-generated (Claude Code, Claude Opus 5.5), 2026-11-14, by `python -m src.backtest`. Derives from `data/processed/resales_full.csv` (frozen raw HDB resale file, cleaned), `agent_generated/curated_data/hdb_bto_launch_prices.csv` (transcribed HDB annexes), `agent_generated/curated_data/hdb_subsidy_recovery_rates.csv` and `config/comparables.yaml`. All figures come from `backtest_results.csv`; regenerated on each run. No LLM calls.

## What was measured
For every 3-, 4- and 5-room row in HDB's launch annexes, the tool's resale benchmark was computed **as it would have been known the month before launch** (`as_of` = launch month minus one; a leakage check in code fails if any comparable is later). The benchmark is the **town ladder** (no street step), lease-matched (> 80 years left), with the annex's floor area. The discount is `d_mid = 1 - HDB price-range midpoint / lease-matched median`. 2-room Flexi and 3Gen rows are excluded (thin or no resale equivalent).

**Headline rows:** 4-room, benchmark confidence high or medium, no variant (balcony). 54 rows over 7 launches (Standard 26, Plus 16, Prime 12). A class figure with fewer than 5 rows is shown as "too few".

**Disclosure:** Nov 2026 was examined before this backtest (`analysis/discount_validation.md`, 2026-11-09) and prompted one change to the comparables window (street step 36 to 12 months, failure F21). The discount itself was never set on it. The town ladder used here was not changed.

## Headline line
- Standard 4-room, all launches: median d_mid **37.6%** (IQR 32.9% to 41.0%, n 26).
- Share of Standard rows with d_mid above the tool's current 0.30: **20 of 26**. All headline rows: 43 of 54.
- Leave-one-launch-out, 4-room: implied price inside HDB's published range in **47 of 54** rows (Standard 21 of 26); mean absolute error versus the range midpoint 7.0%.
- Acceptance check: Nov 2026 Sembawang Anchor, town ladder: benchmark $650,000 (tight, n 236), midpoint $370,000, d_mid 0.4308 (expected 1 - 370000/650000 = 0.4308).

## Falsifier check (from `fable_followup.md` section 2)
- *Held-out launch mostly outside HDB's ranges:* no launch has most rows outside (Table F).
- *Time trend in the Standard discount:* slope +1.03 points per launch (the plan's example of a problem was +2). Town mix changes over time (Table A note), so this is not a clean time effect.
- *Town effects larger than class effects:* region medians span 27.7% to 39.4%; class medians span 32.6% to 37.6%. Region and class overlap, so this is indicative only.
- *12-month window changes the result:* cannot be tested here (Table B note).
- *Plus and Prime larger than Standard?* **No.** Pooled over launches, Plus (35.3%) and Prime (32.6%) sit **below** Standard (37.6%), and HDB's own comparables give the same pattern (Table D). The sentence "Plus and Prime projects show larger discounts, consistent with HDB's stated additional subsidies" is **not supported** by this backtest and must not be used.

## Table A: per launch (4-room headline rows)
| Launch | n | Median d_mid | IQR | Min | Max | Standard median |
|---|---|---|---|---|---|---|
| 2024-10 | 14 | 34.5% | 32.0% to 37.5% | 22.7% | 41.3% | 35.5% |
| 2025-02 | 5 | 36.2% | 32.8% to 38.0% | 26.2% | 40.0% | 38.0% |
| 2025-07 | 8 | 32.3% | 29.1% to 33.3% | 24.6% | 42.8% | 28.9% |
| 2025-10 | 9 | 34.8% | 33.4% to 37.7% | 23.3% | 39.4% | 34.8% |
| 2026-02 | 6 | 37.1% | 31.6% to 43.7% | 29.8% | 50.0% | 41.5% |
| 2026-06 | 6 | 38.1% | 35.7% to 41.2% | 29.9% | 44.2% | 42.1% |
| 2026-11 | 6 | 35.4% | 29.7% to 37.2% | 27.5% | 43.1% | 39.0% |

Time trend in the Standard discount (least-squares slope on launch order): **+1.03 points per launch**. Caution: the Standard rows change town mix over time, so this slope mixes a time effect with a town effect. Standard towns per launch: 2024-10 (6): BUKIT BATOK, JURONG WEST, PASIR RIS, SENGKANG, WOODLANDS; 2025-02 (3): WOODLANDS, YISHUN; 2025-07 (4): BUKIT PANJANG, SEMBAWANG, TAMPINES, WOODLANDS; 2025-10 (5): BEDOK, JURONG EAST, SENGKANG, YISHUN; 2026-02 (3): SEMBAWANG, TAMPINES; 2026-06 (3): SEMBAWANG, WOODLANDS; 2026-11 (2): SEMBAWANG, YISHUN.

## Table B: by classification (4-room headline rows)
| Class | n | d_mid median (IQR) | d_mid_12m median (IQR) |
|---|---|---|---|
| Standard | 26 | 37.6% (32.9% to 41.0%) | 37.6% (32.9% to 41.0%) |
| Plus | 16 | 35.3% (30.4% to 37.3%) | 35.3% (30.4% to 37.3%) |
| Prime | 12 | 32.6% (31.5% to 35.1%) | 32.6% (31.5% to 35.1%) |
| All | 54 | 34.8% (31.3% to 38.1%) | 34.8% (31.3% to 38.1%) |

`d_mid_12m`: every ladder step limited to 12 months (recent-only benchmark). 53 of 54 headline rows already use the 12-month "tight" step, so the variant can only move the other 1; the window falsifier cannot fire on this sample. Across all 3-, 4- and 5-room rows, 14 of 121 change.

## Table C: by region group (4-room headline rows)
| Region (judgement mapping) | n | d_mid median (IQR) | Classes in group |
|---|---|---|---|
| Central | 17 | 34.7% (32.6% to 36.2%) | Prime 11, Plus 6 |
| East | 10 | 27.7% (25.0% to 30.8%) | Plus 6, Standard 4 |
| North | 15 | 38.3% (34.7% to 42.5%) | Standard 15 |
| North-East | 7 | 39.4% (36.5% to 40.1%) | Plus 4, Standard 3 |
| West | 5 | 32.8% (30.5% to 37.6%) | Standard 4, Prime 1 |

Regions and classes overlap heavily (Plus and Prime projects sit mostly in Central and mature towns), so this table cannot separate a town effect from a class effect.

## Table D: does the yardstick matter? (4-room headline rows)
| Class | vs lease-matched (primary) | vs all leases | vs HDB's comparables |
|---|---|---|---|
| Standard | 37.6% (32.9% to 41.0%) | 31.0% (25.3% to 38.2%) | 36.0% (32.9% to 40.6%) |
| Plus | 35.3% (30.4% to 37.3%) | 2.3% (-8.8% to 30.1%) | 33.7% (32.1% to 40.0%) |
| Prime | 32.6% (31.5% to 35.1%) | 29.2% (28.1% to 31.2%) | 36.2% (32.5% to 37.5%) |
| All | 34.8% (31.3% to 38.1%) | 29.3% (15.7% to 34.5%) | 35.5% (32.3% to 39.8%) |

HDB's comparables are chosen by HDB, from nearby flats; a secondary, upper-leaning yardstick.

## Table E: how wide are HDB's own ranges? (4-room headline rows)
| Class | n | Median HDB range width / midpoint | Median d_at_low - d_at_high (points) |
|---|---|---|---|
| Standard | 26 | 23.4% | 15.7% |
| Plus | 16 | 27.7% | 18.4% |
| Prime | 12 | 32.1% | 21.7% |
| All | 54 | 28.7% | 18.4% |

## Table F: leave-one-launch-out (primary test, 4-room)
For each launch, the per-class median d_mid of the **other six** launches is applied to its benchmark. Implied price = benchmark x (1 - calibrated discount). Error = implied / HDB midpoint - 1 (positive = the tool would have priced too high).

| Held-out launch | Rows | Inside HDB range | Mean error vs mid | Mean abs error | Max abs error | Rows on pooled fallback |
|---|---|---|---|---|---|---|
| 2024-10 | 14 | 12 of 14 | -3.0% | 6.1% | 16.0% | 0 |
| 2025-02 | 5 | 5 of 5 | -1.8% | 6.0% | 15.4% | 0 |
| 2025-07 | 8 | 6 of 8 | -4.6% | 7.4% | 17.6% | 0 |
| 2025-10 | 9 | 8 of 9 | -1.7% | 5.5% | 19.2% | 0 |
| 2026-02 | 6 | 4 of 6 | 5.3% | 11.0% | 29.5% | 0 |
| 2026-06 | 6 | 6 of 6 | 6.2% | 7.5% | 16.6% | 0 |
| 2026-11 | 6 | 6 of 6 | -1.3% | 7.4% | 11.2% | 0 |
| **All** | 54 | **47 of 54** | -0.8% | 7.0% | 29.5% | 0 |

By class:

| Class | Rows | Inside HDB range | Mean error vs mid | Mean abs error |
|---|---|---|---|---|
| Standard | 26 | 21 of 26 | -1.8% | 8.4% |
| Plus | 16 | 14 of 16 | -0.3% | 7.8% |
| Prime | 12 | 12 of 12 | 0.9% | 3.2% |

Compared with simpler rules. HDB's range is wide (median about 29% of its midpoint, Table E), so "inside the range" is a lenient test; the mean absolute error is the stricter one.

| Discount rule (all leave-one-launch-out except the fixed one) | Rows | Inside HDB range | Standard inside | Mean error vs mid | Mean abs error |
|---|---|---|---|---|---|
| Fixed 0.30 (tool today) | 54 | 38 of 54 | 15 of 26 | 8.1% | 10.2% |
| One pooled median, all classes | 54 | 48 of 54 | 22 of 26 | 0.5% | 7.3% |
| Per-class median (primary) | 54 | 47 of 54 | 21 of 26 | -0.8% | 7.0% |

## Table G: expanding window (secondary, 4-room)
Calibrated only on launches strictly earlier than the held-out one. Early folds rest on one or two launches.

| Held-out launch | Rows | Inside HDB range | Mean error vs mid | Mean abs error | Max abs error | Rows on pooled fallback |
|---|---|---|---|---|---|---|
| 2025-02 | 5 | 5 of 5 | 0.4% | 7.1% | 12.6% | 0 |
| 2025-07 | 8 | 6 of 8 | -5.1% | 7.6% | 17.3% | 0 |
| 2025-10 | 9 | 9 of 9 | 2.4% | 5.8% | 13.2% | 0 |
| 2026-02 | 6 | 3 of 6 | 7.5% | 12.0% | 28.9% | 0 |
| 2026-06 | 6 | 6 of 6 | 5.7% | 7.3% | 16.9% | 0 |
| 2026-11 | 6 | 6 of 6 | -1.3% | 7.4% | 11.2% | 0 |
| **All** | 40 | **35 of 40** | 1.4% | 7.7% | 28.9% | 0 |

## Table H: class gap versus HDB's subsidy recovery rate (4-room headline rows)
HDB says recovery rates are "commensurate with the extent of the additional subsidies". Gap = median d_mid of the class minus median d_mid of Standard in the same launch. Nothing is fitted to this; it is a consistency check.

| Launch | Plus minus Standard (median d_mid) | Plus recovery rate | Prime minus Standard | Prime recovery rate |
|---|---|---|---|---|
| 2024-10 | +0.1 pts (n 7 vs 6) | 6-8% | -3.9 pts (n 1 vs 6) | 9% |
| 2025-02 | -5.2 pts (n 1 vs 3) | 8% | -1.8 pts (n 1 vs 3) | 9% |
| 2025-07 | n/a | not recorded | +3.5 pts (n 4 vs 4) | 11-12% |
| 2025-10 | +4.6 pts (n 1 vs 5) | 7% | -1.4 pts (n 3 vs 5) | 10-14% |
| 2026-02 | -0.9 pts (n 2 vs 3) | 6% | -8.8 pts (n 1 vs 3) | 12% |
| 2026-06 | -5.7 pts (n 2 vs 3) | 8% | -12.2 pts (n 1 vs 3) | 10-14% |
| 2026-11 | -11.1 pts (n 3 vs 2) | not recorded | -1.3 pts (n 1 vs 2) | not recorded |

## Secondary: 3-room and 5-room (headline rows, d_mid median and IQR)
| Flat type | Standard | Plus | Prime | All |
|---|---|---|---|---|
| 3 ROOM | 38.4% (32.8% to 41.7%) | 36.6% (29.9% to 39.5%) | 37.3% (35.1% to 39.3%) | 37.3% (32.8% to 41.1%) |
| 5 ROOM | 29.9% (22.4% to 32.0%) | none | none | 29.9% (22.4% to 32.0%) |

## Nov 2026: town ladder versus the tool's street step
The tool's live rows use the street step (12 months, named streets); the backtest uses the town ladder. Shown at the annex area and at the tool's assumed 93 sqm so nobody thinks the two disagree by accident. A street row whose step reads "tight" had fewer than 30 street sales in 12 months, so the town ladder ran instead (this is why the tool's Sembawang row matches the town figure since the 2026-11-14 window change).

| Project | Area | Basis | Lease-matched median | n | Step | d_mid |
|---|---|---|---|---|---|---|
| Bayshore Oasis | 90 | street step (BEDOK STH RD; UPPER EAST COAST RD) | $985,444 | 52 | street | 31.8% |
| Bayshore Oasis | 93 | street step (BEDOK STH RD; UPPER EAST COAST RD) | $985,444 | 52 | street | 31.8% |
| Bayshore Oasis | 90 | town ladder (backtest) | $928,000 | 145 | tight | 27.5% |
| Sembawang Anchor | 93 | street step (ADMIRALTY DR; ADMIRALTY LINK) | $650,000 | 236 | tight | 43.1% |
| Sembawang Anchor | 93 | town ladder (backtest) | $650,000 | 236 | tight | 43.1% |

## 4-room rows outside the headline
| Launch | Project | Type | Variant | Confidence | Step | n | d_mid |
|---|---|---|---|---|---|---|---|
| 2025-10 | Bishan Terraces | 4 ROOM |  | low | nearby | 483 | 36.1% |
| 2026-06 | Lakeview Cascadia | 4 ROOM |  | low | nearby | 552 | 39.2% |
| 2026-11 | Plantation Dew | 4 ROOM |  | low | nearby | 890 | 33.9% |
| 2026-11 | Toa Payoh Hillside | 4 ROOM | balcony | high | tight | 242 | 33.2% |

## All 4-room headline rows
| Launch | Project | Town | Class | Area | HDB mid | Benchmark | n | Step | Comparables' median lease (y) | d_mid | d_mid_12m | d_hdb |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2024-10 | Central Trio @ AMK | ANG MO KIO | Plus | 89 | $542,000 | $915,888 | 91 | tight | 93.4 | 40.8% | 40.8% | 34.5% |
| 2024-10 | Bayshore Vista | BEDOK | Plus | 89 | $604,000 | $781,000 | 104 | tight | 92.1 | 22.7% | 22.7% | 30.8% |
| 2024-10 | Bayshore Palms | BEDOK | Plus | 89 | $589,000 | $781,000 | 104 | tight | 92.1 | 24.6% | 24.6% | 32.5% |
| 2024-10 | Kembangan Wave | BEDOK | Plus | 89 | $522,500 | $781,000 | 104 | tight | 92.1 | 33.1% | 33.1% | 31.8% |
| 2024-10 | Merpati Alcove | GEYLANG | Plus | 89 | $588,500 | $935,000 | 95 | tight | 94.8 | 37.1% | 37.1% | 39.9% |
| 2024-10 | Kallang View | KALLANG/WHAMPOA | Plus | 89 | $618,500 | $970,000 | 206 | tight | 93.0 | 36.2% | 36.2% | 40.2% |
| 2024-10 | Towner Breeze | KALLANG/WHAMPOA | Plus | 90 | $624,500 | $970,000 | 207 | tight | 93.0 | 35.6% | 35.6% | 41.2% |
| 2024-10 | Crawford Heights | KALLANG/WHAMPOA | Prime | 90 | $663,500 | $970,000 | 207 | tight | 93.0 | 31.6% | 31.6% | 27.4% |
| 2024-10 | West BrickVille @ Bukit Batok | BUKIT BATOK | Standard | 93 | $390,000 | $630,000 | 492 | tight | 94.2 | 38.1% | 38.1% | 35.2% |
| 2024-10 | Taman Jurong Skyline | JURONG WEST | Standard | 93 | $362,000 | $580,000 | 159 | tight | 92.7 | 37.6% | 37.6% | 41.8% |
| 2024-10 | Costa Riviera I & II | PASIR RIS | Standard | 94 | $538,000 | $729,000 | 46 | tight | 90.4 | 26.2% | 26.2% | 20.7% |
| 2024-10 | Fernvale Oasis | SENGKANG | Standard | 93 | $367,000 | $625,000 | 723 | tight | 90.2 | 41.3% | 41.3% | 37.0% |
| 2024-10 | Fernvale Sails | SENGKANG | Standard | 94 | $416,000 | $625,000 | 723 | tight | 90.2 | 33.4% | 33.4% | 34.3% |
| 2024-10 | Marsiling Ridge | WOODLANDS | Standard | 93 | $393,000 | $590,000 | 251 | tight | 93.3 | 33.4% | 33.4% | 37.4% |
| 2025-02 | Stirling Horizon | QUEENSTOWN | Plus | 89 | $651,500 | $970,000 | 173 | tight | 87.8 | 32.8% | 32.8% | 32.9% |
| 2025-02 | Tanjong Rhu Parc Front | KALLANG/WHAMPOA | Prime | 90 | $637,500 | $999,000 | 216 | tight | 92.7 | 36.2% | 36.2% | 36.6% |
| 2025-02 | Woodlands North Verge | WOODLANDS | Standard | 94.5 | $446,500 | $605,000 | 227 | tight | 92.9 | 26.2% | 26.2% | 33.6% |
| 2025-02 | Chencharu Vines | YISHUN | Standard | 93.5 | $348,000 | $580,000 | 365 | tight | 92.2 | 40.0% | 40.0% | 41.9% |
| 2025-02 | Chencharu Green | YISHUN | Standard | 94 | $359,500 | $580,000 | 365 | tight | 92.2 | 38.0% | 38.0% | 40.0% |
| 2025-07 | Alexandra Peaks | BUKIT MERAH | Prime | 89 | $665,500 | $980,000 | 195 | tight | 91.3 | 32.1% | 32.1% | 37.4% |
| 2025-07 | Alexandra Vista | BUKIT MERAH | Prime | 90 | $661,000 | $980,000 | 195 | tight | 91.3 | 32.6% | 32.6% | 37.8% |
| 2025-07 | Clementi Emerald | CLEMENTI | Prime | 90 | $671,000 | $965,000 | 61 | tight | 88.7 | 30.5% | 30.5% | 35.9% |
| 2025-07 | Toa Payoh Ascent | TOA PAYOH | Prime | 89 | $680,000 | $1,041,000 | 204 | tight | 94.0 | 34.7% | 34.7% | 39.3% |
| 2025-07 | Bangkit Breeze | BUKIT PANJANG | Standard | 94 | $410,000 | $610,000 | 103 | tight | 89.5 | 32.8% | 32.8% | 33.1% |
| 2025-07 | Sembawang Beacon | SEMBAWANG | Standard | 94 | $370,500 | $647,800 | 431 | tight | 93.8 | 42.8% | 42.8% | 41.2% |
| 2025-07 | Simei Symphony | TAMPINES | Standard | 93 | $577,000 | $765,000 | 341 | tight | 94.5 | 24.6% | 24.6% | 15.3% |
| 2025-07 | Woodlands North Grove | WOODLANDS | Standard | 94.5 | $466,000 | $620,888 | 205 | tight | 92.2 | 24.9% | 24.9% | 32.5% |
| 2025-10 | Oak Ville @ AMK | ANG MO KIO | Plus | 90 | $582,000 | $960,000 | 77 | tight | 91.9 | 39.4% | 39.4% | 42.2% |
| 2025-10 | Redhill Peaks | BUKIT MERAH | Prime | 90 | $659,500 | $990,000 | 181 | tight | 91.2 | 33.4% | 33.4% | 36.6% |
| 2025-10 | Berlayar Residences | BUKIT MERAH | Prime | 90 | $683,000 | $990,000 | 181 | tight | 91.2 | 31.0% | 31.0% | 30.9% |
| 2025-10 | Mount Pleasant Crest | TOA PAYOH | Prime | 89 | $672,500 | $1,060,000 | 237 | tight | 93.8 | 36.6% | 36.6% | 40.6% |
| 2025-10 | Ping Yi Court | BEDOK | Standard | 93 | $561,000 | $860,000 | 105 | tight | 90.8 | 34.8% | 34.8% | 29.4% |
| 2025-10 | Teban Heights | JURONG EAST | Standard | 94 | $468,000 | $610,000 | 48 | recent+ | 88.4 | 23.3% | 29.1% | 29.4% |
| 2025-10 | Fernvale Plains | SENGKANG | Standard | 94 | $408,000 | $673,444 | 702 | tight | 89.3 | 39.4% | 39.4% | 32.8% |
| 2025-10 | Yishun Glade | YISHUN | Standard | 93 | $379,000 | $608,000 | 375 | tight | 90.0 | 37.7% | 37.7% | 35.7% |
| 2025-10 | Chencharu Grove | YISHUN | Standard | 93 | $398,500 | $608,000 | 375 | tight | 90.0 | 34.5% | 34.5% | 36.2% |
| 2026-02 | Tampines Nova | TAMPINES | Plus | 93 | $530,500 | $770,888 | 312 | tight | 93.8 | 31.2% | 31.2% | 32.2% |
| 2026-02 | Kim Keat Crest | TOA PAYOH | Plus | 89 | $539,500 | $1,080,000 | 241 | tight | 93.8 | 50.0% | 50.0% | 44.4% |
| 2026-02 | Redhill Peaks | BUKIT MERAH | Prime | 90 | $673,000 | $1,000,000 | 157 | tight | 91.2 | 32.7% | 32.7% | 34.3% |
| 2026-02 | Sembawang Voyage | SEMBAWANG | Standard | 93 | $363,000 | $653,000 | 357 | tight | 94.0 | 44.4% | 44.4% | 42.4% |
| 2026-02 | Sembawang Deck | SEMBAWANG | Standard | 93 | $382,000 | $653,000 | 357 | tight | 94.0 | 41.5% | 41.5% | 39.4% |
| 2026-02 | Tampines Bliss | TAMPINES | Standard | 94 | $540,500 | $770,000 | 299 | tight | 93.8 | 29.8% | 29.8% | 25.2% |
| 2026-06 | Kebun Baru Ridge | ANG MO KIO | Plus | 89 | $618,000 | $995,000 | 89 | tight | 92.0 | 37.9% | 37.9% | 35.3% |
| 2026-06 | Kebun Baru Breeze | ANG MO KIO | Plus | 90 | $646,500 | $995,000 | 89 | tight | 92.0 | 35.0% | 35.0% | 32.3% |
| 2026-06 | Berlayar Rise | BUKIT MERAH | Prime | 90 | $701,000 | $1,000,000 | 150 | tight | 90.1 | 29.9% | 29.9% | 30.1% |
| 2026-06 | Sembawang Portico | SEMBAWANG | Standard | 93 | $378,500 | $654,000 | 259 | tight | 92.8 | 42.1% | 42.1% | 40.9% |
| 2026-06 | Sembawang Brook | SEMBAWANG | Standard | 93 | $365,000 | $654,000 | 259 | tight | 92.8 | 44.2% | 44.2% | 43.0% |
| 2026-06 | Woodgrove Acres | WOODLANDS | Standard | 93 | $395,000 | $640,000 | 177 | tight | 91.3 | 38.3% | 38.3% | 43.6% |
| 2026-11 | Bayshore Sails | BEDOK | Plus | 90 | $669,000 | $928,000 | 145 | tight | 93.9 | 27.9% | 27.9% | 29.2% |
| 2026-11 | Bayshore Oasis | BEDOK | Plus | 90 | $672,500 | $928,000 | 145 | tight | 93.9 | 27.5% | 27.5% | 28.8% |
| 2026-11 | Merpati Meadow | GEYLANG | Plus | 89 | $635,500 | $990,888 | 61 | tight | 89.8 | 35.9% | 35.9% | 37.1% |
| 2026-11 | Toa Payoh Hillside | TOA PAYOH | Prime | 90 | $677,000 | $1,086,500 | 242 | tight | 93.9 | 37.7% | 37.7% | 33.0% |
| 2026-11 | Sembawang Anchor | SEMBAWANG | Standard | 93 | $370,000 | $650,000 | 236 | tight | 91.6 | 43.1% | 43.1% | 39.5% |
| 2026-11 | Chencharu Acres | YISHUN | Standard | 93 | $390,500 | $600,000 | 336 | tight | 89.1 | 34.9% | 34.9% | 35.3% |

## Decision (user, 2026-11-14, follow-up step 3)
One number plus a band: the Standard 4-room median (37.6%, rounded) with the Standard IQR (32.9% to 41.0%) as the band. No per-class table, time trend or town split. These are stated as limitations:
- **Class:** Plus and Prime discounts are not larger than Standard (falsifier section), so a per-class discount is not used.
- **Time:** the Standard discount drifts about +1.0 points per launch, confounded with town mix; a constant discount may understate recent launches.
- **Town:** region medians vary more than class medians; the tool has too few launches per town to set a discount by town.
- **Window:** the 12-month variant could not be tested (almost every row already uses the 12-month step).

## Caveats
- **Lease is not matched to 99 years.** The lease-matched comparables have a median remaining lease shown per row above (mostly high 80s to low 90s); part of any measured discount pays for the extra years of a new 99-year lease.
- **Plus and Prime prices include extra subsidies** recovered on resale, so their discount is not comparable to Standard; classes are kept separate.
- **Small samples.** Prime and Plus have few rows per launch; Table H gaps rest on one to three rows per class per launch.
- **Benchmark choice.** The calibrated discount applies to the town-ladder lease-matched benchmark it was measured against; the tool's live rows use a street step (see the Nov 2026 table).
- **Tengah** has no resale history; its rows use neighbours (low confidence) and sit outside the headline.
- **Region groups** are a judgement mapping written in `src/backtest.py`, not an official classification.
- Annex areas given as a range (e.g. 93-96 sqm) use the midpoint.
