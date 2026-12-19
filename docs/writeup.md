# Raahat · Winter rescue dispatch for Delhi

At 1:40 AM, a control-room operator needs to answer three questions quickly. Who has waited longest in the cold? Which van can reach them? Where can the whole group stay?

Delhi’s shelter board recorded 5,164 occupants on 18 December 2026. Its network listed 20,900 beds, but only 248 of 383 locations reported. A missing count could look like an empty shelter.

Raahat replays a night of fictional calls against that public snapshot. It groups probable duplicates, highlights reports requiring emergency escalation, and uses waiting time and exposure to prioritize the remaining queue. An operator can inspect why a van was selected, correct a report or close a full shelter. The planner estimates vacancies from recent history, penalizes uncertainty and routes groups to compatible shelters within the overnight window.

On 20 seeded simulated nights with identical calls, Raahat left 39% fewer people unreached at 4 AM than an oldest-first dispatcher (19.0 vs 31.2 per night), drove 23% fewer van-kilometres and reached 6.7% more high-risk people. These results depend on approximate locations and simulated calls; field validation is still needed.

Where AWS fits: Amazon EC2 runs the planner and app, CloudFront serves it over HTTPS, Amazon Location Service provides the road travel-time matrix, and Amazon Bedrock (Nova, through Strands Agents) extracts editable fields from Hinglish report text. The optimizer, not the model, makes every routing decision. A serverless version on API Gateway, Lambda, DynamoDB, S3 and EventBridge is in the repository as the scale-out design.

AI tools used: OpenAI Codex, Claude, ECC (agent harness), UI UX Pro Max (design system) and the apple-design skill (motion, materials, typography).
