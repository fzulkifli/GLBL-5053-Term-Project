# Sensitivity analysis (stage 6)

> **Provenance:** AI-generated (Claude Code), 2026-10-21, by `python -m src.sensitivity`. Derives from `config/assumptions.yaml`, `config/comparables.yaml`, `config/scoring.yaml`, `config/personas.yaml` and the frozen resale data. Regenerated on each run.

One assumption is varied at a time; everything else stays at its default. "Top option" is the rank-1 option. A flip is reported between two adjacent grid values, so it is exact to one grid step. The model is unchanged by this analysis.

## P1 Long-term BTO buyer

Default top option: **BTO SBW01 Sembawang**

| Assumption | Default | Top option holds across the grid? | Rank-flip points |
|---|---|---|---|
| BTO price discount vs resale-equivalent | 30% | no | 19% to 20%: no option meets the must-haves to BTO SBW01 Sembawang |
| BTO build time, launch to key collection (months) | 42 | yes, no flips | none |
| HDB loan interest rate (p.a.) | 2.6% | no | 4.4% to 4.5%: BTO SBW01 Sembawang to no option meets the must-haves |
| Lease-matched benchmark threshold (years) | 80 | yes, no flips | none |
| Household savings ($) | $80,000 | no | $60,000 to $65,000: no option meets the must-haves to BTO SBW01 Sembawang |
| Persona minimum remaining lease (years) | 95 | no | 90 to 91: Resale: older / all leases (Sembawang) to BTO SBW01 Sembawang |
| Weight on affordability (others rescaled in proportion) | 0.40 | yes, no flips | none |
| Weight on waiting (others rescaled in proportion) | 0.30 | yes, no flips | none |
| Weight on region (others rescaled in proportion) | 0.30 | yes, no flips | none |

## P2 Budget-focused resale buyer

Default top option: **Resale: older / all leases (Bedok)**

| Assumption | Default | Top option holds across the grid? | Rank-flip points |
|---|---|---|---|
| BTO price discount vs resale-equivalent | 30% | yes, no flips | none |
| BTO build time, launch to key collection (months) | 42 | yes, no flips | none |
| HDB loan interest rate (p.a.) | 2.6% | no | 3.3% to 3.4%: Resale: older / all leases (Bedok) to BTO SBW01 Sembawang; 4.4% to 4.5%: BTO SBW01 Sembawang to no option meets the must-haves |
| Lease-matched benchmark threshold (years) | 80 | yes, no flips | none |
| Household savings ($) | $80,000 | no | $45,000 to $50,000: no option meets the must-haves to Resale: older / all leases (Bedok) |
| Weight on affordability (others rescaled in proportion) | 0.40 | yes, no flips | none |
| Weight on waiting (others rescaled in proportion) | 0.30 | yes, no flips | none |
| Weight on region (others rescaled in proportion) | 0.30 | yes, no flips | none |

## Reading this

- A flip point near the default means the recommendation is fragile to that assumption; a flip far away, or none, means it is robust.
- The weights are changed one at a time with the other two rescaled in proportion; joint changes are not explored.
- Grids: discount 0 to 60% (1 pt), build time 24 to 66 months, rate 1% to 6% (0.1 pt), lease threshold 60 to 95 years, savings $20K to $300K ($5K), minimum lease 60 to 99 years, weights 0 to 1 (0.01).
