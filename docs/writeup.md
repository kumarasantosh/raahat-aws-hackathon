# Raahat · Winter rescue dispatch for Delhi

At 1:40 AM, a control-room operator needs to answer three questions quickly. Who has waited longest in the cold? Which van can reach them? Where can the whole group stay?

Delhi’s shelter board recorded 5,164 occupants on 18 December 2026. Its network listed 20,900 beds, but only 248 of 383 locations reported. A missing count could look like an empty shelter.

Raahat replays a night of fictional calls against that public snapshot. It groups probable duplicates, highlights reports requiring emergency escalation, and uses waiting time and exposure to prioritize the remaining queue. An operator can inspect why a van was selected, correct a report or close a full shelter. The planner estimates vacancies from recent history, penalizes uncertainty and routes groups to compatible shelters within the overnight window.

Across 20 seeded simulations, Raahat reached 556 high-risk people before 4 AM. An oldest-first dispatcher reached 521. That 6.7% difference depends on approximate locations, estimated travel and an assumed apparent temperature of 5°C. Field validation is still needed.

The AWS design uses API Gateway for commands and updates, Lambda for planning and ingestion, DynamoDB for session state, S3 for snapshots and EventBridge for replanning. Optional Amazon Location adapters supply travel times and geocoding. Bedrock Nova can extract editable fields through Strands. The optimizer makes routing decisions.

We built and tested the demo locally using Codex, ECC and UI UX Pro Max. Live AWS deployment remains unverified.
