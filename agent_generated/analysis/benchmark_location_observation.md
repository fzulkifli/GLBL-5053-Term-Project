# Observation: the BTO price benchmark selects by lease, not by location

> **Provenance:** AI-generated (Claude Code), 2026-11-22. An observation about the model, not a failure (the user's classification). Derives from the 3D map (`agent_generated/outputs/map3d/`), `select_comparables` run on `data/processed/resales.csv` with `config/comparables.yaml` and `bto_projects.csv`. Prompted by the user's question on the Sembawang render: "why does the benchmark use flats that are so far away and not the ones closer".

## What the map shows
The orange blocks (the resales that set each BTO price) are not the blocks next to the site.
- **Sembawang Anchor (SBW01), 4-room:** 236 sales in 69 blocks, mostly around Canberra MRT (Canberra St, Canberra Cres, Canberra Walk, Montreal Link, Sembawang Cres), about 2 km from the site. Only 4 blocks are on Admiralty Link, next to the site.
- **Bayshore Oasis (BDK01), 4-room:** 52 sales in 7 blocks, all on Bedok South Road, at the eastern end of the street. Of the 20 Bedok South Road blocks with any 4-room resale, 16 pass the floor-area tolerance and 7 also pass the lease filter.

## Why
The model never measures distance (town-level, no geocoding, decision of 2026-10-20). The BTO price uses the **lease-matched** benchmark (remaining lease > 80 years):
1. Street step (SBW01: Admiralty Dr, Admiralty Link): 12 lease-matched sales, below `min_comparables: 30`. Fails.
2. Town step `tight` (all of Sembawang, area tolerance): 236 sales with > 80 years left. Used.

The blocks near the site were built 1999 to 2004 and have about 73 to 79 years left, so the lease filter drops nearly all of them. The 2015 to 2020 blocks around Canberra have 89 to 94 years left and pass.

| Sembawang 4-room, by street | Typical year built | Median lease left | Sales > 80 yrs |
|---|---|---|---|
| Admiralty Dr, Sembawang Dr/Cl/Vista, Canberra Rd, Wellington Circle, Montreal Dr | 1999 to 2004 | 73 to 79 yrs | almost none (Sembawang Dr 36, Admiralty Link 38) |
| Canberra St/Cres/Walk/View, Montreal Link, Sembawang Cres | 2015 to 2020 | 89 to 94 yrs | nearly all |

The all-leases benchmark (shown beside it in the app) does use the nearby streets: SBW01 street step, 57 sales on Admiralty Dr/Link.

## Reading
- **For the current design:** a BTO carries a fresh 99-year lease, so long-lease comparables are the fairer price reference; older nearby flats are cheaper partly because of their shorter lease.
- **Against it:** location within the town is ignored. In practice the BTO price is "what newer 4-room flats in Sembawang sell for", and any price difference between the Canberra side and the Admiralty side carries into the estimate.
- Related open item: street price vs town calibration for Bayshore Oasis (HANDOVER next step 5).

## Possible responses (not started; user to decide)
1. **Lease-length model** (HANDOVER item 6): adjust older nearby sales for their shorter lease instead of excluding them, so blocks next to the site can count.
2. **Distance-based comparables** (HANDOVER item 7): choose by distance to the site. Breaks the no-geocoding decision; the 3D map already holds the coordinates.
3. Either change needs the discount backtest re-run, since the 0.38 discount was calibrated on the current method. Lowering the 80-year threshold only to pull in nearby blocks would be tuning toward a desired result and is not recommended.

## Design rationale: why lease and street come before distance (added 2026-11-28 at the user's request)
Figures: 4-room resales, Dec 2025 to Nov 2026 (`data/processed/resales.csv`), median price per sqm.

1. **Lease is the larger price driver within a town.** Sembawang: 70 to 80 years left $5,778/sqm, 90+ years $7,183/sqm (+24%). Bedok: under 60 years $5,769/sqm, 90+ years $10,107/sqm (+75%). Within Sembawang's > 80-year sales, blocks near the site sell at $6,125/sqm (median lease 83.6 years) and the rest of the town at $7,097/sqm (91.8 years): the gap lines up with lease, not with being near the site. This is consistent with lease mattering more than location within one town; it is a comparison of medians, not a controlled estimate.
2. **Match the product being priced.** A BTO comes with a fresh 99-year lease. A nearby flat with 75 years left is a different product; using it would understate the BTO's resale-equivalent value unless the price is adjusted for lease, and a lease adjustment model was judged too complex for the timeline.
3. **Street is a distance proxy that needs no geocoding.** The resale data has street names but no coordinates. Distance would need geocoding about 243,000 sales through OneMap: an external dependency, rate limits, and a reproducibility risk, outside the four-week solo scope (no-geocoding decision, 2026-10-20). The street step uses the project's own streets first, so location counts whenever there is enough data.
4. **Enough data for a stable median.** The ladder needs at least 30 comparables. A tight radius around a new site often has too few long-lease sales (Sembawang's own streets: 12), so the ladder widens to the town rather than relying on a handful of sales.
5. **It is validated as a whole.** The 0.38 discount was calibrated on this exact method, and held out one launch at a time it put 47 of 54 4-room estimates inside HDB's published range (Nov 2026: 6 of 6). Any average gap from ignoring distance is absorbed by the discount.

**Honest limits:** the discount corrects location bias only on average, not per project; within-town price differences (Canberra side versus Admiralty side) carry into each estimate; HDB's own annexes compare with *nearby* resale flats, so distance is a legitimate basis that this tool trades away for simplicity and reproducibility. Distance-based comparables with a lease adjustment are the natural next step (future work).
