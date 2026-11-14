# Research Notes

> **Provenance:** AI-generated (Claude Code, 2026-10-20) from web searches and one live API probe. Secondary sources (blogs, aggregators) are marked as such; nothing here is saved raw material. Not yet reviewed by the user.

Researched 2026-10-20. Figures marked **VERIFY** came from secondary sources or conflicting sources and must be checked against official HDB / CPF pages before they go into code.

## 1. Resale data (the frozen dataset)
- Source: data.gov.sg, "Resale flat prices based on registration date from Jan-2017 onwards", resource ID `d_8b84c4ee58e3cfc0ece0d773c8ca6abc`. Open Data Licence.
- Pages: [dataset view](https://data.gov.sg/datasets/d_8b84c4ee58e3cfc0ece0d773c8ca6abc/view), [collection 189](https://data.gov.sg/collections/189/datasets/d_8b84c4ee58e3cfc0ece0d773c8ca6abc/view).
- **Probed directly on 2026-10-20:** the `datastore_search` endpoint returns `success: true`, 243,060 total rows, latest month `2026-10`.
- Fields: month, town, flat_type, block, street_name, storey_range, floor_area_sqm, flat_model, lease_commence_date, remaining_lease, resale_price, _id. All values arrive as text except resale_price; cleaning must cast types.
- No latitude/longitude and no BTO prices. Coordinates would need geocoding (only needed for optional commute/parent-proximity criteria).
- The API pages results (default 100 rows), so ingestion needs offset/limit paging. Rate limits were announced from 31 Dec 2025; an API key may help. Search pages disagreed on coverage dates, but the live probe settles it.
- HDB caveats: excludes transactions that may not reflect full market price (relatives, part-share); prices are indicative only. Cite this in limitations.
- Earlier datasets (2012-2016) exist but are out of scope for a frozen recent window.
- **Freeze plan:** download once, record the pull date, row count and SHA-256 hash in the provenance log, and never refetch.

## 2. Upcoming BTO project data (unresolved in interview, resolved here)
- No machine-readable feed of BTO launch details was found. Launch details (location, flat types, indicative prices, estimated waiting time, Prime/Plus/Standard class, subsidy recovery rate) are published on HDB's [MyNiceHome sales launch pages](https://www.mynicehome.gov.sg/get-started/hdb-bto-sales-launch/) and summarised by blogs.
- **Recommendation:** hand-enter 5 to 8 projects from a single recent launch into a small versioned CSV, with a source URL and retrieval date per row. This is allowed by the "log provenance" rule and keeps the project reproducible.
- Source conflict: blog posts and the official page listed different project names for the June 2026 launch, and waiting times varied by source. Always take the official page as the authority and record the discrepancy.
- Relevant fields per project: classification (Prime / Plus / Standard), MOP (5 years Standard; 10 years Plus/Prime), subsidy recovery rate on resale for Plus/Prime (examples 12% to 14%), estimated waiting time (examples from under 3 years to about 4.5 years). **VERIFY** all against the official page.
- Prime/Plus restrictions matter for the "restrictions" criterion, but that criterion is not must-have.

### 2a. November 2026 launch (added 2026-10-20)
- User stated the next sales exercise is November 2026 and pointed to https://homes.hdb.gov.sg/home/landing. On 2026-10-20 that URL returned HTTP 503 (maintenance page), so **no official figures have been captured yet**. Retry later.
- Secondary sources (blogs, not official) agree on the outline: about 7,960 flats (one says 7,970) in 7 projects across 6 towns, moved from October to November. Sources: [Little Big Red Dot](https://littlebigreddot.com/november-2026-bto-7960-flats-bedok-geylang-sembawang-tengah-toa-payoh-yishun/), [PropertyNet](https://propertynet.sg/october-2026-bto-launch-preview-bedok-toa-payoh-geylang-flats/), [Nexdoor](https://www.nexdoor.sg/insights/november-2026-bto-bedok-geylang-sembawang-tengah-toa-payoh-yishun), [The Property Collective](https://thepropertycollective.sg/insights/november-2026-bto-launch-guide).
- Reported towns/projects: Bedok (two Bayshore projects, about 860 and 1,640 flats), Geylang (Mattar, about 440), Sembawang (Sembawang North, about 1,310), Tengah (Garden Avenue, about 710, includes 3Gen flats), Toa Payoh (Caldecott, about 1,430 plus Community Care Apartments), Yishun (Chencharu, about 1,580).
- Reported to be preliminary: prices, Prime/Plus/Standard classes and the application window were not yet confirmed. Do not enter any of these in `bto_projects.csv` until the official page loads.
- One source says the launch moved to let buyers get eligibility letters under a new $16,000 BTO income ceiling. This partly corroborates the earlier "raised to $16,000 from 24 Aug 2026" claim, but it is still secondary. **VERIFY** on official HDB/MyNiceHome pages.
- Design consequence: the November launch spans Bedok, Geylang, Toa Payoh, Sembawang, Tengah and Yishun, so region preference will differentiate projects well.

## 3. Grants and eligibility (VERIFY everything)
- Sources conflict on the BTO income ceiling ($14,000 versus a claimed rise to $16,000 from 24 Aug 2026) and on the maximum EHG ($80,000 older figure versus $120,000 for families after 20 Aug 2024).
- Consistent across sources: EHG family income ceiling $9,000, tiered by income; Proximity Housing Grant is for resale buyers (S$20,000 within 4 km, S$30,000 same flat).
- Sources: [HomeJourney](https://www.homejourney.sg/blog/hdb-eligibility-schemes-grants-2026-rules-explained-homejourney-202601081801), [Little Big Red Dot](https://littlebigreddot.com/bto-income-ceiling-16000-august-2026/), [99.co](https://www.99.co/blog/singapore/hdb-grants-for-couples/).
- **Design consequence:** put every grant number and income cap in one config file with a source URL and date, and make the grant table an explicit assumption that the UI displays. Do not hard-code figures in logic.
- Important: PHG applies to resale, EHG applies to both BTO and resale. A fair BTO-versus-resale comparison must give each route only the grants it is entitled to.

## 4. LLM access and cost
- OpenRouter exposes an OpenAI-compatible API at `https://openrouter.ai/api/v1/chat/completions` (Bearer key). Source: [OpenRouter Haiku 4.5 page](https://openrouter.ai/anthropic/claude-haiku-4-5/api).
- Claude Haiku 4.5 is listed there at $1 / $5 per million input / output tokens and supports tool use. A third-party page lists a newer Haiku 5.5 at much lower prices; **VERIFY on openrouter.ai** before relying on it.
- **Budget estimate (cap $1-3):** about 4 personas x 6 projects, with roughly 25 explainer calls at about 3k tokens in and 600 out, plus the same count for the plain-LLM baseline. That is about 150k input and 30k output tokens, roughly $0.30 at Haiku 4.5 prices. Caching responses to disk and re-running evaluation from cache keeps repeated runs at $0.
- Put the key in a gitignored `.env`. Do not paste it into notes or chat.

## 5. Modelling notes
- Resale-equivalent benchmark: select comparables by same flat type, same or nearby town, a recent window (for example the latest 12 months), and similar floor area; report median, interquartile range and n. When n is below a threshold, widen the filters in explicit steps and flag low confidence.
- A new BTO has a roughly 99-year lease while resale comparables have decayed leases. The benchmark must state this gap: either compare unadjusted and call the result "resale-equivalent, lease-unadjusted", or apply a simple lease adjustment as a labelled assumption. Recommend the first for v1.
- Waiting time as a cost: months of wait times a monthly housing cost (current rent or shelter cost) is the transparent v1 measure. It is an assumption the persona supplies.
- Affordability needs loan rules (MSR, LTV, interest rate, CPF usage). **VERIFY** current HDB loan terms before coding.
- Sensitivity analysis: vary weights, grant amounts, waiting-time cost and comparable window, and report the smallest perturbation that changes the top-ranked project (rank-flip point).
