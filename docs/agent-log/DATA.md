# Data gate

- Snapshot fetched once, 2026-12-19 13:14:28 UTC from [DUSIB](https://www.delhishelterboard.in/occupancy-report/). Summary and parsed rows agree on 383 locations, 20,900 beds, 5,164 occupied, 248 reporting on 18 Dec. History omits NA and preserves reported zeroes.
- Manually transcribed the first three columns of the [scanned fleet roster](https://delhishelterboard.in/main/wp-content/uploads/2026/11/Rescue-Teams-2026-27.pdf). Starts use the first located shelter in each cluster. Van IDs and capacity are simulation assumptions.
- Area centroids cover all rows. Confidence 0.2 denotes a rough manual locality, never a verified entrance. Several shelters share positions. Tags derive from names. Verify site, capacity and eligibility with staff before operational use.
- Amazon Location geocoding is optional and untested against live AWS. USE_PLACES=1 makes billable Storage queries for estimates below or equal to 0.2. Overrides above 0.2 win. Call ingest.fetch only within the twice daily schedule.
- Seed 7 has 163 synthetic reports. ECC TDD started with a failing import. Python 3.12 pytest reached 4 passed. Ruff ran on ingest and simulator.
