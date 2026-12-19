# Raahat · Delhi winter night rescue

Raahat is a dispatch planner for Delhi's winter night-rescue vans: which van goes to which person, in what order, and to which shelter that can actually take them.

**Live demo:** {{LIVE_URL}} · **Video:** {{VIDEO_URL}}

**Result on 20 simulated nights (same calls for both policies):** Raahat left **39% fewer people in the cold at 4 AM** than oldest-first dispatch (19.0 vs 31.2 per night), drove **23% fewer van-km**, and reached **6.7% more high-risk people**. [Details](bench/results.md).

![Delhi night rescue landing page](docs/landing.png)

## Why this matters

In January 2025 the [National Human Rights Commission](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2097653) took notice of a media report citing an NGO estimate of about 474 deaths in Delhi that winter. The figure is a reported claim. The [DUSIB winter action plan](https://delhishelterboard.in/main/wp-content/uploads/2025/11/Final-Winter-Action-Plan-2025-26.pdf) describes the overnight rescue system. A citywide bed total cannot tell dispatchers whether a specific group has a suitable destination or a van can reach it by 04:00.

## Run locally

On this Mac, open **run.command**. On a clean checkout install uv and Node 22 with npm, then run these commands at the repository root.

```sh
uv venv --python 3.12
uv pip install -r requirements-dev.txt
npm ci --prefix web
npm run build --prefix web
.venv/bin/python local.py
```

Visit http://127.0.0.1:8080. The loopback server serves the static export and the Python engine. Map tiles require internet and WebGL. Session state is in memory. Restarting resets it. For frontend development run the API as above, then run `NEXT_PUBLIC_API_URL=http://127.0.0.1:8080 npm run dev --prefix web`. For a static host configure the API URL at build time. The static files alone cannot run the Python solver.

## Try a dispatch

1. Choose **Watch a simulated night**. Seed 7 opens at 01:40 IST. Pause, drag the clock anywhere from 22:00 to 04:00, or switch between 1×, 30× and 60×.
2. Select **Why?** to inspect priority, ETA and bed confidence. **Manage shelter** opens the affected site. Mark it full and return to the board to see the replacement. Select a van, then **Open crew view** to record a pickup, drop or unsuccessful search.
3. Use **Report** to place a pin and confirm editable fields. Use fictional text only. Unresponsive reports stay in the emergency queue and are excluded from shelter routing. The app cannot call an ambulance. Open **Full night** for the saved seed comparison.

![Simulation board](docs/control.png)

## Data and assumptions

| Input | Provenance and limits |
|---|---|
| Shelters | [DUSIB occupancy](https://www.delhishelterboard.in/occupancy-report/) for 18 December 2026, retrieved 19 December at 18:44 IST. The 248 reporting locations recorded 5,164 occupants. All 383 locations total 20,900 beds. Missing reports make the actual number of available beds uncertain. |
| Coordinates and tags | Approximate manual area centroids, sometimes shared. Name-based tags plus CSV overrides need staff review. Unknown occupancy incurs a penalty. Older reports use median occupancy from available history. |
| Vans | 13 clusters and agencies transcribed from the [2026–27 roster](https://delhishelterboard.in/main/wp-content/uploads/2026/11/Rescue-Teams-2026-27.pdf). No crew contacts. Starts and six seats per van are assumptions. |
| Reports | Synthetic Poisson arrivals near Delhi landmarks. All operator edits remain simulated. |
| Local travel and weather | Straight-line distance × 1.35 at 25 km/h, two minutes per stop and 5°C assumed apparent temperature. Lines link stops schematically. [OpenFreeMap](https://openfreemap.org/quick_start/) with OpenMapTiles and OpenStreetMap attribution. |
| Optional AWS inputs | Amazon Location Places, Routes and map styles. [Open-Meteo](https://open-meteo.com/) current Delhi apparent temperature. Strands and Bedrock Nova extract fields only after an explicit request. Manual entry works without a model. |

## Planner and evidence

Exposure grows with waiting time. Temperature, age, wet clothing, group size and blanket availability affect a heuristic score. Connected reports within 75 metres and 30 minutes merge using maximum group size. CP-SAT assigns compatible estimated beds, then OR-Tools routes pickup and delivery pairs under seat and time limits. Penalties favor high-priority calls. An independent audit checks assignment, capacity, eligibility, precedence and cutoff. [Engineering decisions](docs/decisions.md) discuss tradeoffs.

Across **20 simulated nights**, Raahat left a mean of **19.0** people unreached at 04:00 versus **31.2** for oldest-first dispatch with a nearest free van (**39% fewer**). Mean estimated van distance was 921 versus 1,195 km (**23% fewer**). Mean nightly median report-to-shelter time was 39.25 versus 44.71 minutes. Raahat reached **556** people classified high risk at intake before 04:00 versus **521** (**+6.7%**). See [results and spread](bench/results.md). This measures two simulated policies, with no estimate of lives saved.

The full-night benchmark commits routes in ten-minute batches. The interactive replay uses ten-minute checkpoints with interpolated positions, onboard commitments and fresh projections at the selected minute. An edit updates the projection immediately. Checkpoint history may differ from earlier projected paths. The current queue comparison and the saved full-night results answer different questions. No service-zone preference is applied without verified boundaries.

## Verify

```sh
.venv/bin/python -m pytest -q
.venv/bin/python -m contracts.generate
npm run typecheck --prefix web
.venv/bin/python -m e2e.audit
.venv/bin/python -m bench.compare
.venv/bin/playwright install chromium
.venv/bin/python e2e/smoke.py
```

The browser check needs the running local server. It updates screenshots. Regenerate sample payloads with `.venv/bin/python -m contracts.fixtures_build`. The parser fixture is an illustrative schema example. Refresh DUSIB only through the rate-limited ingest schedule, at most twice per day.

## Running on AWS

![Live AWS architecture](docs/architecture-live.png)

| Service | Role in the live demo |
|---|---|
| Amazon EC2 | Runs the FastAPI server, the OR-Tools planner and the static Next.js export (`local.py`) |
| Amazon CloudFront | HTTPS URL in front of the instance |
| Amazon Bedrock (Nova) via Strands Agents | Turns Hindi, Hinglish or English report text into editable fields. Never sets priority, routes or beds |
| Amazon Location Service | Road travel-time matrix for vans, calls and candidate shelters (Delhi boundary polygon), cached; approximate travel as labelled fallback |
| AWS IAM, Amazon CloudWatch | Instance role with least privilege for Bedrock and Location; service logs |

Live weather comes from Open-Meteo (apparent temperature for Delhi), with a labelled 5°C fallback. Step-by-step console guide: [deploy/DEPLOY.md](deploy/DEPLOY.md).

**Serverless scale-out design (in repo, not the live demo).** ![Serverless design](docs/architecture.png)

`template.yaml` defines the same planner on API Gateway (HTTP + WebSocket), Lambda (containerized OR-Tools), DynamoDB, S3 and EventBridge, with Amplify Hosting for the frontend. Its adapters are tested with mocks; see the [SAM guide](backend/README.md).

**Safety and access.** This is a simulation for evaluation. It is not an emergency service or a medical triage tool. No account login, separate signed crew links or role isolation are implemented. A single browser session shares a bearer token across views. Protect the API and add operator identity, audit logs and verified shelter contacts before wider use. Never put real caller data in the demo.

Built with OpenAI Codex, Claude, ECC workflows, UI UX Pro Max design tooling, the apple-design skill (emilkowalski). MIT license for project code. Third-party data, fonts, map tiles and libraries remain subject to their respective terms.
