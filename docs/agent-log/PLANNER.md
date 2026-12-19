# Planner verification

ECC TDD workflow from Raahat section 7. Operators need eligible beds, capacity-safe routes before 04:00 and a separate integrity check.

| Scope | Evidence |
| --- | --- |
| Routing, priority, load, triage, stability, deduplication and stale beds | Initial pytest collection failed on missing plan. After implementation 9 tests passed. |
| Independent audit, merged reports, cutoff priority and onboard delivery | First audit rejected a merged female report as incompatible. The auditor now traverses connected components independently. |
| Final verification | `python -m pytest planner -q --cov=planner --durations=2` equivalent from planner-only worktree showed 13 passed, 94% coverage including tests, 3 upstream SWIG deprecation warnings. 13 vans, 150 reports and 350 shelters completed in 1.54 s. |
| Benchmark | `python -m bench.compare` ran twice on identical final cohorts with unchanged results. See [comparison](../../bench/results.md). |

Assumptions include family-only placement for groups and two minutes handling per stop. Travel times can come from a caller-supplied matrix. Distance totals are always estimated. Committed pickup changes cost 15 objective minutes. No cluster-area bias is applied without matching service-area boundaries. Routing timeouts use a labelled sequential fallback. Infeasible onboard drops are flagged for manual crew intervention and fail the independent audit. Local tests cover the Python planner, not AWS deployment.
