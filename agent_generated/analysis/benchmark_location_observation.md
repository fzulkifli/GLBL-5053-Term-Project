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
