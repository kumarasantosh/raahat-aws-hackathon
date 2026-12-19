# Engineering decisions

## 001 · Assign beds before routing

A group stays together. CP-SAT considers up to eight nearby compatible shelters and penalizes stale or missing reports. Routing then treats each match as a pickup and delivery pair. This keeps the search manageable and makes the shelter choice explainable. An assignment that looks good before routing can become unreachable, and the two stages can miss a better joint solution. The next cycle can recover it. Existing onboard riders take priority. The planner accepts previous routes and charges a 15-minute change cost for switching the next pickup. Replay recomputes from checkpoints and does not persist that preference across every update.

At a thousand open reports, partition candidates by zone with overlap, retain a shared ledger for bed reservations, and solve a rolling horizon. Check cross-zone handovers and time-window violations independently.

## 002 · One on-demand DynamoDB table

Control clients need the last consistent board. A session metadata record points to a compressed plan containing the visible vans, beds and queue. Conditional revision checks keep a slow solve from publishing over a later edit. The sparse lookup index lists active nights and socket subscribers. A single metadata row limits simultaneous writes and the 100-edit cap bounds growth. Move event history to separate items before operating at larger scale. Track matrix cells, model tokens, Lambda duration, gateway messages, storage and fan-out per night before estimating cost.

## 003 · Separate the simulation from the public snapshot

Citizen calls are private. Use generated reports, a reproducible seed, and clearly labeled operator edits. The occupancy feed contains aggregate data and uncertain location evidence. Store only shelter columns and anonymized fleet information. The full-night benchmark fixes cohorts so slower service cannot improve its own numbers through extra duplicate merging. Human review is required before any real deployment.
