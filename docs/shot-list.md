# Raahat · Shot list for voice-over v4 (≈2:35 total)

Each row = one screen recording clip. Durations are how long the clip stays on screen. Record each clip separately (a few seconds longer than listed), then trim to the voice-over in your editor.
Record from the **live CloudFront link**, Chrome 1440×900, zoom 110%, fresh incognito window per take (seed 7 opens at 01:40).

| # | Time | Voice-over (start of line) | Screen recording | Secs |
|---|---|---|---|---|
| 1 | 0:00 | "It's one-forty in the morning…" | Black card, white clock ticking 01:40 (make in editor) | 8 |
| 2 | 0:08 | "Last night, Delhi's shelters had beds for twenty thousand…" | Landing: slow push-in on headline (5,164 / 20,900) | 5 |
| 3 | 0:13 | "…Only five thousand got inside." | Landing: hover 2–3 shelter bubbles so the readout changes; dashed "didn't report" rings visible | 4 |
| 4 | 0:17 | "The beds aren't the problem…" | Landing: source line + "135 of 383 didn't report" | 3 |
| 5 | 0:20 | "Raahat is a dispatch planner…" | Click **Watch a simulated night** → control room loads | 3 |
| 6 | 0:23 | "…the control room, thirteen van crews…" | Control room wide: map, queue, 13 vans | 5 |
| 7 | 0:28 | "Shelters, vans and weather are real. Tonight's calls are simulated." | Zoom on **SIMULATED NIGHT** badge + feels-like temperature | 4 |
| 8 | 0:32 | "A call comes in, in Hinglish." | Click **Report** → form opens | 2 |
| 9 | 0:34 | "'Kashmere Gate. An old man…'" | Typing the Hinglish text (**speed up 2–3× in editor**, or paste it) | 5 |
| 10 | 0:39 | "Amazon Bedrock, running Nova through Strands Agents…" | Click **Extract fields with Bedrock** → Age = elderly, No blanket = on | 5 |
| 11 | 0:44 | "…turns those words into fields the operator checks." | Flip one switch, drop the pin, **Confirm** | 3 |
| 12 | 0:47 | "It only reads. It never decides." | Back on board: new call sits high in the queue | 3 |
| 13 | 0:50 | "The planner decides, and shows why." | Tap **High risk** segment, then **All** | 4 |
| 14 | 0:54 | "Priority rises with cold, waiting time, age…" | Open the chevron on the elderly call: van, stop, ETA, shelter, reason | 7 |
| 15 | 1:01 | "Repeat calls about the same person merge into one rescue." | Open a merged call (its Why panel shows **Split cluster**) | 4 |
| 16 | 1:05 | "Shelters that didn't report count as uncertain, not empty." | Map: hover a **grey** shelter pin (stale) | 4 |
| 17 | 1:09 | "Then it matches each person to a shelter that fits… within six seats and the four AM cutoff." | Map: select a van → route line; right panel **seat dots** | 7 |
| 18 | 1:16 | "Anyone unresponsive never goes to a shelter… call one-one-two." | Scroll queue to top: red **Call 102 / 112** row | 5 |
| 19 | 1:21 | "And every plan is checked live by a separate auditor… Plan audited." | Zoom on map chip: **✓ Plan audited** | 6 |
| 20 | 1:27 | "Two AM. His shelter fills up." *(music stops)* | Why panel → **Manage shelter** → caretaker screen | 4 |
| 21 | 1:31 | *(silence)* "The caretaker taps once." | Tap **Mark full** → number drops to **0** | 4 |
| 22 | 1:35 | "Raahat re-plans in seconds. New shelter. New route." *(music back)* | Back to board: route redraws, Why panel names a new shelter | 6 |
| 23 | 1:41 | "The crew's phone already knows." | Crew view (phone width): next stop → tap **Picked up** | 5 |
| 24 | 1:46 | "All of this runs on AWS." | `docs/architecture-live.png` | 3 |
| 25 | 1:49 | "EC2 runs the planner, behind CloudFront." | EC2 console (instance running) → CloudFront distribution | 5 |
| 26 | 1:54 | "Amazon Location gives real road times across Delhi." | Map chip reads **Road matrix** | 4 |
| 27 | 1:58 | "Amazon Bedrock reads every report." | Terminal/CloudWatch log line of the Bedrock call → `/health` showing `"bedrock": true, "routes": true` | 5 |
| 28 | 2:03 | "And a serverless version on Lambda and DynamoDB is ready to scale." | `template.yaml` in editor or `docs/architecture.png` | 4 |
| 29 | 2:07 | "Twenty simulated nights, same calls…" | Drag the timeline (shows replay), then **Full night** segment | 5 |
| 30 | 2:12 | "Thirty-nine percent fewer people still outside at four AM…" | Landing: **19.0 vs 31.2** + pills | 7 |
| 31 | 2:19 | "Every winter night, the clock runs out at four…" | Black card, clock ticks to 04:00 | 5 |
| 32 | 2:24 | "…no one's still waiting when it does." | Logo + live link + repo + "Simulation · not an emergency service · call 112" | 8 |
| | | | **Total** | **≈2:32** |

## Clips to record before editing (checklist)
- [ ] Landing: headline push-in, bubble hover, source line, evidence section (clips 2–4, 30)
- [ ] Control room: load, wide, badge, filters, Why panel, merged call, grey pin, van route + seats, 112 row, audit chip, timeline drag, Full night (5–7, 13–19, 29)
- [ ] Report flow with Bedrock working on the live link (8–12)
- [ ] Shelter full → re-plan → crew Picked up (20–23); reset with a fresh incognito window between takes
- [ ] AWS: architecture image, EC2 console, CloudFront console, Road matrix chip, Bedrock log, /health, template.yaml (24–28)
- [ ] Black clock cards at 01:40 and 04:00 (1, 31) and the end card (32), made in the editor

## Tight spots
- Clips 9–11: Bedrock takes a few seconds to respond; cut the wait in the editor, or use a 1.5× speed-up while the spinner shows.
- Clip 15: find a merged call before recording (open a few Why panels; the merged one shows **Split cluster**).
- If the cut runs over 2:50, shorten clips 3, 13 and 29 first. Never cut 10, 21–22, 25–27.
