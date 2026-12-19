# Book radar rubric

Edit this file to match how your business wins and loses accounts. `/book-radar` reads it on
every run. Change weights after a quarter of results: look at which accounts actually churned,
shrank or expanded, and move weight toward the signals that called it. Keep a dated line in the
changelog at the bottom so score changes can be traced to rubric changes.

## Dimensions

Each scores 0 (no concern / no signal) to 3 (strong). `R` = feeds the risk score, `E` = feeds the
expansion score. `n/v` when the data isn't visible.

| Dimension | Feeds | Weight | 0 | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| Consumption pacing (vs. commit or ramp) | R | 25 | 70-100% | 55-70% | 40-55% | < 40% or falling 3+ months |
| Capacity pressure (saturation) | E (+R if errors) | 20 | < 90% | 90-100% | 100-115% | > 115%, or rate-limit/throttle events |
| Adoption breadth (use cases, seats) | R / E | 15 | ≥ 2 in production, seats ≥ 70% active | 1 in production | pilots only, or seats < 50% | none live, or a pilot stalled 60+ days |
| Stakeholder coverage | R | 15 | champion + exec active | one of the two | champion only, exec dark 90d+ | champion left or no contact 60d+ |
| Engagement recency | R | 10 | call < 30d | 30-60d | 60-90d | > 90d |
| Support heat | R | 10 | none open | low/medium open | high open, or any open 30d+ | P1/high open 30d+, or tied to churn talk |
| Renewal exposure | R | 5 | > 9 months | 6-9 | 3-6 | < 3 months, or NextStep older than 45 days |
| Expansion signal | E | (scored separately) | none | interest mentioned | named use case + sponsor | sponsor + success criteria + budget timing |

Risk score = weighted average of the R dimensions that are visible, scaled to 0-100.
Expansion score = average of capacity pressure, adoption breadth (as headroom) and expansion signal, scaled to 0-100.

## Priority

`priority = max(risk, expansion) × (1 + log10(ARR / median ARR in book))`, floored at the raw score.
Big accounts rank higher at the same score; a small account with a severe signal still surfaces.

## Thresholds

- **At risk**: risk ≥ 55. Counted in "ARR at risk".
- **Expansion ready**: expansion ≥ 60 and no open upsell opp → "pipeline not yet in an opp".

## Changelog

- 2026-12-19: initial weights.
