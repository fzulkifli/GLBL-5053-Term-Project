# Grant, income-ceiling and loan verification

> **Provenance:** AI-generated (Claude Code), 2026-10-21. Derives from official pages and PDFs saved unmodified in `raw_materials/official_grants_2026-10-21/` (hashes in [../PROVENANCE.md](../../PROVENANCE.md)). The machine-readable values are in [../config/assumptions.yaml](../../config/assumptions.yaml). PDF text was extracted with `pypdf`; web pages were read through a fetch tool that summarises, so figures from pages (not PDFs) are only as good as that reading. Please spot-check the ones that drive results.

## The conflicts in the earlier notes are resolved
| Earlier conflict | Answer | Why |
|---|---|---|
| BTO income ceiling $14,000 vs $16,000 | **$16,000 is current** for typical families (new HDB flats, HDB loan, resale with CPF Housing Grant). $14,000 was the previous figure. | HDB "Annex A: Revised Income Ceilings" (announced 22 Aug 2026) lists Previous $14,000, Revised $16,000. Extended families: $24,000 (unverified, see below). |
| EHG maximum $80,000 vs $120,000 | **$120,000** (first-timer families). $60,000 for singles. | HDB's current EHG amount table starts at $120,000. The $80,000 table is the pre-2024 version. |
| HDB loan LTV 80% / 85% | **75%** | MyNiceHome loan guide. Older sources show the earlier limits. |

## Key figures (all in `config/assumptions.yaml` with status)
- **EHG (first-timer families):** income ceiling $9,000 a month. Amount by average monthly household income runs from $120,000 (up to $1,500) down to $5,000 ($8,501 to $9,000) in 16 bands. A separate table applies to a first-timer paired with a second-timer (half the income, up to $60,000).
- **Resale flats:** CPF Housing Grant up to $80,000 (2- to 4-room) or $50,000 (5-room or bigger) for families, income ceiling $16,000. Proximity Housing Grant $30,000 (live with parents or child) or $20,000 (within 4 km). Combined family maximum $230,000. EHG on resale needs the CPF Housing Grant first.
- **HDB loan:** 2.6% a year (CPF OA rate plus 0.1 point, reviewed quarterly), up to 75% LTV, up to 25 years (shortest of 25, 65 minus average age, flat's remaining lease minus 20). MSR 30% of gross monthly income; tenure plus average applicant age at most 65. Bank loan: LTV 75%, TDSR 55%, up to 30 years.

## Corrections from the user's review (2026-10-21)
- **Dates:** the user states the income-ceiling change was announced 23 Aug 2026 and took effect 24 Aug 2026. Recorded as `user-provided`. The HDB announcement page showed "Published Date 22 August 2026" when I read it, and Annex A gives 24 Aug only for EC tenders, so the announcement date differs by a day and neither date is yet on an official page we saved.
- **Resale and loan ceilings:** the CPF Housing Grant for resale flats and the HDB housing loan are both $16,000 for families (MyNiceHome loan guide: "$16,000 for families and $8,000 for singles"; Annex A). Each now has its own entry in the config.
- **Extended-family ceiling ($24,000): marked `unverified`.** The only source is footnote `*` on Annex A, Table A1 (HDB): "The revised income ceiling for extended families is $24,000 (i.e. 1.5 times of that for typical families), and the income for each family nucleus cannot exceed $16,000." It is on no other page we saved, and the footnote applies only to the starred columns, whose layout did not extract cleanly. It stays unverified until confirmed.
- **Loan tenure and age:** added as `max_tenure_plus_average_applicant_age: 65`. The MyNiceHome loan guide says: "Repayment period: 25 years, or 65 years minus the average age of applicants, or remaining lease of flat minus 20 years, whichever is the shortest."
- **Official sources only:** every figure now names a source id and URL on hdb.gov.sg, mynicehome.gov.sg (HDB's portal), cpf.gov.sg or mnd.gov.sg. The MAS page is no longer cited: MSR, TDSR and the bank-loan LTV now come from the CPF Board page "3 differences between HDB loan and bank loan" (updated 12 Jun 2026), and the 30-year bank tenure from the MyNiceHome loan guide. The 3% loan-eligibility rate floor appeared on no HDB, CPF or MND page we could read (the HDB 2022 press release URL returns an error), so **it was removed from the config**.

## Still uncertain
1. **Dates of the ceiling revision:** user-provided, see above.
2. **Extended-family $24,000:** unverified.
3. **Short-lease and 2-room Flexi flats** have a lower ceiling ($8,000, previously $7,000). Check which applies if a November project is that type.
4. **Singles:** the MyNiceHome loan guide says $8,000 for the HDB loan, and Annex A's singles table appears to differ. Singles are probably out of scope.
5. **MyNiceHome is not an hdb.gov.sg domain.** It is HDB's portal (logo "MyNiceHome by HDB", feedback link to hdb.gov.sg), but its footer does not name HDB. The resale CPF Housing Grant amounts ($80,000 and $50,000) were read only there; the EHG tables come from hdb.gov.sg and the Proximity Housing Grant amounts are also on the CPF page.
6. **EHG ceiling of $9,000** was not mentioned in the August 2026 revision; assumed unchanged.
7. **Interest rate 2.6%** moves with the CPF OA rate each quarter; confirm before the final demo.
8. No page gives an effective date for grant amounts; "retrieved 2026-10-21" is when we read them.

## What this unblocks
Stage 4 can now be written against `config/assumptions.yaml`. Still needed first: the November 2026 BTO project details (the official HDB page was unavailable earlier) and the four demo personas.
