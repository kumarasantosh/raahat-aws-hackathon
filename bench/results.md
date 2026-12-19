# Twenty simulated Delhi nights

Seeds 1–20. Mean ± population standard deviation. Both policies commit complete trips in ten-minute batches and retry outstanding reports with available crews. Both use the same incoming reports, shelter constraints, deduplication within each incoming batch (fixed cohorts across policies), 5°C apparent temperature assumption, two minutes per stop and approximate travel at 25 km/h with 1.35× straight-line distance. Medical calls are excluded. High risk means a heuristic score ≥1.5 at intake. Times are per person sheltered. Short routing search uses up to ten solutions or 350 ms per batch. Results may vary near solver time limits.

| Metric | Raahat | FIFO nearest free van |
|---|---:|---:|
| highRiskReached | 27.80 ± 6.82 | 26.05 ± 6.83 |
| medianMinutesToShelter | 39.25 ± 9.52 | 44.71 ± 13.21 |
| unreachedBefore4am | 19.00 ± 7.01 | 31.20 ± 11.11 |
| vanKm | 921.21 ± 179.41 | 1194.61 ± 208.19 |

Raahat reached 556 high-risk people before 04:00 across 20 simulated nights. FIFO reached 521 (+6.7% relative change for Raahat).

Reproduce with `python -m bench.compare` from the repository root. Per-seed values are in [results.json](results.json).
