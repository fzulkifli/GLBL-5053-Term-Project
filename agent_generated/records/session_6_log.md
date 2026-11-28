# Session 6 log: 3D site map (2026-11-22)

> **Provenance:** AI-generated (Claude Code, Opus 5.5), 2026-11-22, at the user's request. Derives from the session 6 conversation and the files it produced (listed in PROVENANCE.md). The user's contributions are described from what they asked, decided and supplied in the conversation.

## Goal
The user asked for a minimal pydeck 3D map of the Bedok (Bayshore) BTO site on a separate branch, kept isolated from the main app until reviewed. It should show HDB building footprints from data.gov.sg extruded by floor count, the BTO site outline highlighted, and MRT stations as points.

## What happened, step by step

| # | Who | What |
|---|---|---|
| 1 | User | Set the task, the constraints (separate branch, isolated from `app.py`, review before integration) and the data source (data.gov.sg). |
| 2 | Claude | Created branch `feature/bayshore-3d-map`. Found that the footprint dataset has no floor count and only street *codes*, while the HDB Property Information table has floor counts and street *names*. Joined them by learning the code-to-name mapping from shared block numbers (92% of footprints nationwide, 100% near Bayshore). |
| 3 | Claude | Project settings block writes to `raw_materials/`. Respected the block: downloaded the four datasets to the session scratchpad and registered them as "pending copy by the user". |
| 4 | Claude | No official site polygon exists. Used URA Master Plan 2019 land-use parcels and picked the residential parcel nearest Bayshore MRT, labelled **unconfirmed**. Built the module, a separate Streamlit preview page and tests. |
| 5 | User | **Stopped the commit** ("can i see the render") so they could review the output before anything was saved to git. |
| 6 | User | Asked what the blue blocks represented and **whether they were the resale benchmark**. They weren't: they were every HDB block within 1.2 km. |
| 7 | Claude | Checked against the resale data. Said 20 Bedok South Road blocks had 4-room resales; after building the overlay, corrected this: only 7 blocks actually set the Bayshore Oasis price (floor-area and lease filters). |
| 8 | User | **Asked for the benchmark blocks to be coloured differently.** Claude reproduced the tool's exact benchmark call (tests check that the median and count match the tool). |
| 9 | User | **Simplified the design** (dropped the pale-amber "all-leases only" category) and **asked to add the Sembawang project in the same render.** |
| 10 | Claude | Sembawang's price comes from the whole town (no street match): 236 sales in 69 blocks. Could not locate the Sembawang site among several empty plots, so drew no outline rather than guess, and asked the user. |
| 11 | User | **Supplied the HDB site graphic** for Sembawang Anchor (Straits Times graphics, via Yahoo News). |
| 12 | Claude | Matched the graphic to Master Plan parcel 345966 by shape and landmarks (Admiralty Lane, Sembawang Drive, the ring of Admiralty Link blocks, the canal). |
| 13 | User | **Spotted a model issue from the render:** "why does the benchmark use flats that are so far away and not the ones closer". |
| 14 | Claude | Traced it: the model never measures distance; the 80-year lease filter excludes the 1999 to 2004 blocks near the site, so the price comes from 2015 to 2020 blocks about 2 km away near Canberra MRT. Advised against lowering the threshold just to include nearby blocks (that would tune toward a desired result). |
| 15 | User | **Classified the finding** as an observation about the model, not a failure-log item. Asked for the work to be saved in a sensible folder and deferred the integration decision to the next session. |
| 16 | Claude | Saved renders to `agent_generated/outputs/map3d/`, wrote `analysis/benchmark_location_observation.md`, and updated HANDOVER.md and PROVENANCE.md. Nothing committed. |

## The user's contributions
- **Direction:** defined the feature, its isolation from the main app, and the review-first workflow.
- **Oversight:** stopped the commit to inspect the output first; questioned what the visual actually showed.
- **Design decisions:** benchmark colouring, removing the second benchmark category, combining both projects in one render.
- **Source material:** found and supplied the HDB site graphic that located the Sembawang site, which Claude could not do from the data.
- **Analytical insight:** read the render critically and raised the location-versus-lease question, which exposed how the benchmark really selects comparables. This is the session's main finding about the model.
- **Classification:** decided the finding is a model observation, not a failure.

## Claude's mistakes and corrections
- Overstated the Bedok benchmark at first (20 blocks); corrected to 7 once the exact benchmark call was reproduced.
- A scripted edit put the building-colour line in the wrong loop; caught on review and fixed before running.
- The Sembawang label first sat on the MRT station, which looked like the site location; reworded, then moved to the real site once it was found.
- The headless screenshots often lacked the street basemap, so landmark checks relied on HDB blocks labelled by street name.

## Results
- One pydeck render with both BTO projects: 323 buildings, benchmark blocks in orange, MRT stations, both site outlines (Bayshore unconfirmed, Sembawang matched to HDB's graphic).
- 11 new tests; 124 pass in total.
- One model observation recorded: the BTO price benchmark selects by lease, not location.

## Open at the end of the session
1. The user copies the raw files into `raw_materials/` (Claude is blocked).
2. The user decides how to integrate the map into the tool, then commit and merge.
3. Confirm the Bayshore Oasis parcel.
