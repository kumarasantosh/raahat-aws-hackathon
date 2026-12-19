# Raahat build
Use separate agents in worktrees for Data, Planner and Backend. Lead owns web, integration and QA. Use ECC. Keep local, no publishing, deployments, personal data or credentials.
## 1. The project in one paragraph

**Raahat** is a dispatch planner for Delhi's winter night-rescue vans. Every winter night from 10 PM to 4 AM, Delhi's shelter board (DUSIB) sends a small fleet of rescue vans to pick up homeless people sleeping in the cold and take them to night shelters. Reports arrive at one control room (toll-free 14461 and the "Rain Basera" app), and dispatch is done by phone. Raahat decides **which van goes to which person, in what order, and to which shelter that actually has a free bed of the right kind**, re-planning in seconds when a new report comes in or a caretaker taps "full". Decisions come from a deterministic optimiser; AI only reads free-text reports.

**One line for judges:** *Last night Delhi used 5,164 of its 20,900 shelter beds. People froze anyway. The beds aren't the problem; reaching people is. Raahat routes the rescue vans the way Amazon routes deliveries.* (Re-fetch these numbers at recording time; never hardcode them.)

### Why this problem (evidence, cite in README)
- An NGO counted 474 homeless deaths in Delhi in 56 days (15 Dec 2024 to 10 Jan 2025); the NHRC took suo motu cognisance: https://www.pib.gov.in/PressReleasePage.aspx?PRID=2097653
- DUSIB Winter Action Plan: rescue teams work 10 PM to 4 AM; each team is one vehicle, a driver and two attendants; a central control room passes reports to teams; the Rain Basera app takes a photo + GPS report: https://delhishelterboard.in/main/wp-content/uploads/2025/11/Final-Winter-Action-Plan-2025-26.pdf (2026-27 plan is linked from the Shelter Homes page)
- **Live per-shelter occupancy report** (real data Raahat uses): https://www.delhishelterboard.in/occupancy-report/ . On 19 Dec 2026 it listed 383 locations, 20,900 capacity, last-night occupancy 5,164, with only 248 locations reporting.
- 2026-27 rescue team list (13 vehicles, each tied to a cluster and a Shelter Management Agency): https://delhishelterboard.in/main/wp-content/uploads/2026/11/Rescue-Teams-2026-27.pdf
- Shelter Homes page with all links: https://delhishelterboard.in/main/?page_id=3346

### What is real vs simulated (show this honestly in the UI and video)
| Data | Status |
|---|---|
| Shelters, capacity, nightly occupancy, which shelters reported | **Real**, scraped from the DUSIB occupancy report, snapshotted with timestamp |
| Rescue vans and their clusters | **Real** count and clusters from the 2026-27 PDF. **Strip driver/coordinator names and phone numbers. Never store or show personal data.** |
| Delhi weather (temperature, wind, apparent temperature) | **Real**, Open-Meteo (free, no key) |
| Road travel times, geocoding, map tiles | **Real**, Amazon Location Service |
| Rescue reports from citizens | **Simulated** (the Rain Basera app's reports are not public). Every simulated item carries `simulated: true` and the UI shows a "SIMULATED NIGHT" banner. |

---

## 2. Winning strategy (every agent must keep this in mind)

Judging criteria (from the event page): Idea and impact · Built on AWS (mandatory, must be shown in the video) · Design and usability · Execution ("one feature that runs beats five that almost do") · Demo video (3 min max, no live demo, the video is all judges see).

Patterns of all 14 past winners on this tour, which Raahat must match:
1. **One person, one moment.** Our moment: *1:40 AM, 5°C, the control-room operator at Punarwas Bhawan has 38 open reports and 13 vans.*
2. **The hard part solved visibly.** Ours: dynamic vehicle routing with priorities, van capacity, the 10 PM to 4 AM window, bed-type constraints, stale bed data and duplicate reports.
3. **Code decides, AI only words.** Optimiser decides; Bedrock only extracts fields from report text. Every number on screen comes from code.
4. **Honesty about data.** Real vs simulated labelled everywhere (Vayu, the Air winner, did this and won).

**The headline number** (the equivalent of a before/after): on the same seeded simulated nights, compare Raahat against a **baseline dispatcher** (nearest free van goes to the oldest report, drops at the nearest shelter). Report: high-risk people reached before 4 AM, median minutes from report to shelter, people left unreached, van-km. Show it as one sentence: *"On 20 simulated nights, Raahat reached X% more high-risk people before 4 AM."* Only real computed numbers.

---

## 3. Product scope

### P0 (must ship, in this order)
1. **Data pipeline:** scrape DUSIB occupancy report → `shelters.json` (snapshot + timestamp); parse rescue-van clusters (no personal data); geocode shelters with Amazon Location Places, with a manual overrides CSV; tag shelter type from name (women / family / children / handicapped / de-addiction / general) with a reviewed overrides file.
2. **Night simulator:** seeded generator of reports 10 PM to 4 AM (Poisson arrivals) at plausible hotspots (railway stations, ISBTs, hospital gates, flyovers, near busy shelters), with attributes and Hinglish free text. Replay mode at 1x / 30x / 60x.
3. **Planner (core):** triage score → dedup → bed assignment → vehicle routing → explanations; re-plan on events; baseline dispatcher for comparison.
4. **Backend on AWS:** SAM stack; DynamoDB; HTTP API; WebSocket API for the live board; planner Lambda (container, OR-Tools); EventBridge re-plan tick.
5. **Control-room web app:** live map (vans, reports by risk colour, shelters by free beds), queue, van plans, metrics vs baseline, simulated-night banner, real-data timestamp.
6. **Report text → fields with Bedrock** (Strands Agents), shown as editable chips; operator confirms.
7. **Deployed on Amplify** with a landing page showing today's real shelter numbers and a "Watch a simulated night" button.

### P1 (only after P0 is live)
8. Van crew phone view (`/van?id=`): next stop, who, drop shelter, buttons "Picked up" / "Dropped" / "Not found".
9. Caretaker view (`/shelter?code=`): big +1 / −1 bed buttons and "Full"; triggers re-plan.
10. Citizen report form (`/report`): text + map pin; photo optional and never sent to the model with faces (skip photos entirely if short on time).

### P2 (skip unless far ahead)
Hindi UI toggle, Polly voice instructions for van crews, CSV export for the control room.

**Cut order if behind at Sun 11:00:** P2 → citizen form → caretaker view → van view. Never cut: the planner, baseline comparison, the live map, the real-data snapshot.

---

## 4. Architecture

```
Browser (Next.js static export on AWS Amplify Hosting; MapLibre + Amazon Location maps)
  │ HTTPS (REST)                         │ WSS (live board)
  ▼                                      ▼
API Gateway HTTP API              API Gateway WebSocket API
  │                                      │ ($connect/$disconnect/push)
  ▼                                      ▼
Lambda `api` (Python 3.12) ───────► DynamoDB `Raahat` (single table)
  │  writes report / bed events          ▲
  ▼                                      │
EventBridge (rule on events + 1-min schedule while a night is active)
  ▼
Lambda `planner` (container: Python + OR-Tools, 3008 MB, 60 s)
  ├─ Amazon Location: CalculateRouteMatrix (cached), geocoding at ingest
  ├─ Open-Meteo: weather (cached 15 min)
  └─ writes Plan → DynamoDB → Lambda `push` posts to all WebSocket connections
Lambda `parse-report` (Strands Agents → Amazon Bedrock Nova): text → fields
Lambda `ingest` (scheduled 2×/day): scrape DUSIB occupancy report → S3 snapshot + DynamoDB
S3: data snapshots, geocode cache. CloudWatch: logs, one dashboard.
```
- IaC: **AWS SAM** (`template.yaml`, SAM CLI is on the organisers' open-source list). Region ap-south-1.
- No login in P0: a control-room session token stored hashed; van and shelter links carry signed tokens. State this limitation in the README.
- Respect DUSIB's site: scrape at most twice a day, cache in S3, identify with a polite User-Agent. Never scrape in a loop.

---

## 5. Data model (DynamoDB single table `Raahat`, on-demand)

| PK | SK | Attributes |
|---|---|---|
| `NIGHT#{nightId}` | `META` | date, mode (`simulated`/`live`), seed, speed, startedAt, weatherSnapshot, dataSnapshotKey |
| `NIGHT#{nightId}` | `VAN#{vanId}` | cluster, agency, capacity, lat, lng, status, onboard[], depotShelterCode |
| `NIGHT#{nightId}` | `REPORT#{rid}` | t, lat, lng, text, fields{ageGroup, gender, count, noBlanket, wet, unresponsive, notes}, risk, clusterId, status (`open`/`assigned`/`picked`/`dropped`/`not_found`/`medical`), simulated |
| `NIGHT#{nightId}` | `BED#{code}` | freeEstimate, confidence (`reported`/`stale`/`unknown`), lastUpdate, source (`dusib`/`caretaker`) |
| `NIGHT#{nightId}` | `PLAN#{ts}` | routes[{vanId, stops[{type, ref, eta}]}], assignments{rid: code}, dropped[], metrics, solveMs, reasons{rid: text} |
| `SHELTER#{code}` | `META` | name, type, tags[], capacity, lat, lng, geocodeConfidence, history{date: {day, night}} |
| `CONN#{connectionId}` | `META` | nightId, role, ttl |

---

## 6. Shared contracts (Lead writes first; workers never edit)

`contracts/schema.py` (Pydantic v2) is the single source of truth. Generate `web/src/lib/contract.ts` with `json-schema-to-typescript`.

```python
CONTRACT_VERSION = "1"
ShelterTag = Literal["general","women","family","children","handicapped","deaddiction","hospital_adjacent"]

class Shelter(BaseModel):
    code: str; name: str; type: str; tags: list[ShelterTag]; capacity: int
    lat: float | None; lng: float | None; geocodeConfidence: float | None
    lastNightOccupancy: int | None; reportedLastNight: bool

class BedState(BaseModel):
    code: str; freeEstimate: int; confidence: Literal["reported","stale","unknown"]; lastUpdate: str; source: str

class Van(BaseModel):
    vanId: str; cluster: str; agency: str; capacity: int = 6
    lat: float; lng: float; status: Literal["idle","enroute","full","offline"]; onboard: list[str] = []

class ReportFields(BaseModel):
    ageGroup: Literal["child","adult","elderly","unknown"] = "unknown"
    gender: Literal["male","female","unknown"] = "unknown"
    count: int = 1; noBlanket: bool = False; wet: bool = False; unresponsive: bool = False
    notes: str | None = None

class Report(BaseModel):
    rid: str; t: str; lat: float; lng: float; text: str; fields: ReportFields
    risk: float | None = None; clusterId: str | None = None
    status: Literal["open","assigned","picked","dropped","not_found","medical"] = "open"; simulated: bool

class Stop(BaseModel):
    type: Literal["pickup","drop","depot"]; ref: str; eta: str; people: int

class Route(BaseModel):
    vanId: str; stops: list[Stop]

class Metrics(BaseModel):
    openReports: int; highRiskOpen: int; peopleSheltered: int; medianMinutesToShelter: float | None
    unreachedBefore4am: int; vanKm: float
    baseline: dict[str, float] | None = None     # same metrics for the baseline dispatcher

class Plan(BaseModel):
    planId: str; nightId: str; createdAt: str; routes: list[Route]
    assignments: dict[str, str]                  # rid -> shelter code (or "HOSPITAL")
    dropped: list[str]                           # rids not servable before 04:00
    reasons: dict[str, str]                      # rid -> deterministic explanation
    metrics: Metrics; solveMs: int; solverStatus: str
```
Planner signature (pure, no AWS inside):
```python
def plan(now, vans, reports, beds, shelters, travel, weather, prev: Plan | None) -> Plan
def baseline(now, vans, reports, beds, shelters, travel) -> Plan
def check(plan, vans, reports, beds, shelters) -> list[str]   # independent; empty = all hard rules hold
```
Fixtures in `contracts/fixtures/`: `shelters_small.json` (30 real shelters from the snapshot, geocoded), `night_small.json` (5 vans, 40 reports), `plan_small.json`, `beds_small.json`, `parse_report_response.json`.

---

## 7. Planner spec (the heart; Amazon interviewers will dig here)

### 7.1 Triage risk score (deterministic, `planner/weights.py`, shown in "why" tooltips)
`risk = base(apparentTempC) × exposure(minutesSinceReport) × person(ageGroup, noBlanket, wet, count)`
- base: piecewise from apparent temperature (wind-chill aware), e.g. ≥15°C → 0.2, 10°C → 0.5, 5°C → 0.8, ≤2°C → 1.0. Use Open-Meteo `apparent_temperature` hourly for Delhi.
- exposure grows with waiting time (cap at 2×).
- person multipliers: elderly 1.6, child 1.8, noBlanket 1.4, wet 1.5.
- `unresponsive = true` → status `medical`: never routed to a shelter; show **"Call 102 / 112 now"** at the top of the queue. Raahat is not an emergency medical service; say so in the UI and README.
- These weights are heuristics, not medical science: label them so.

### 7.2 Duplicate merging
DBSCAN with haversine metric: reports within 75 m and 30 minutes merge into one cluster; count = max reported count. Operator can split a cluster.

### 7.3 Bed estimate
`freeEstimate = capacity − lastNightOccupancy − assignedTonight`, confidence `reported`. If the shelter did not report last night: use the median of its last 7 nights → `stale`; no history → `unknown` (allowed only with a penalty). Caretaker taps overwrite with `source: caretaker`. Women/children reports may only go to shelters tagged `women`/`family`/`children`; family groups to `family`; everyone else to `general` first.

### 7.4 Assignment + routing (two stages, re-planned on every event and every 60 s)
1. **Bed assignment:** min-cost assignment (OR-Tools CP-SAT or `linear_solver`) of report clusters to shelters: cost = travel minutes + penalty(stale/unknown), respecting freeEstimate and tags. Prefer shelters within the van's cluster area.
2. **Vehicle routing:** OR-Tools routing with **pickup-and-delivery pairs** (pickup at report, drop at its shelter), van capacity (default 6 people; configurable; labelled as an assumption), time windows ending 04:00, current van positions as starts, and **disjunction penalties proportional to risk** so low-risk stops are dropped first when time runs out. First solution `PATH_CHEAPEST_ARC`, then `GUIDED_LOCAL_SEARCH`, time limit 5 s.
3. **Stability:** keep each van's next committed stop unless the new plan improves the objective by more than a threshold; minimise churn for crews.
4. **Explanations:** for each report, a deterministic sentence from the cost terms ("Van 7, 2nd stop, ETA 01:58. Sent to Lahori Gate shelter: 6 free beds reported last night, 9 min away. Higher priority: elderly, no blanket, 4°C feels-like.").
5. **Travel times:** Amazon Location v2 Routes `CalculateRouteMatrix` (boto3 client `geo-routes`). Verified limits (AWS docs, Routes Quota and Usage): with `RoutingBoundary.Geometry` (pass a polygon around Delhi NCT) up to **500 origins × 500 destinations, max 160,000 cells** per request; with `RoutingBoundary.Unbounded` only 15 × 100 (100 cells), so **always send the Delhi polygon**. Default quota 100 requests/s. Build one matrix per plan over {van positions ∪ open report clusters ∪ candidate shelters (top-k nearest per cluster, k = 8)}, cache by rounded coordinates (≈100 m) for 10 minutes. Fallback when the service fails: haversine × 1.35 at 25 km/h night speed, flagged `approx` in the UI.

### 7.5 Baseline dispatcher (for the headline comparison)
Oldest open report first → nearest idle van → nearest shelter with any free bed, no re-planning. Run both on the same seeded nights in `bench/compare.py`; write `bench/results.md` with mean ± spread over 20 nights. Never invent numbers.

### 7.6 Tests (pytest, `planner/tests/`)
Hand-made tiny cases; capacity never exceeded; women never sent to men's shelters; medical never routed; dropped stops are the lowest-risk ones; re-plan keeps committed stops; `check()` passes on every plan; full-size night (13 vans, ~150 reports, ~350 shelters) plans in < 8 s locally.

---

## 8. AI layer: report text → fields (Strands Agents + Bedrock)

- Lambda `parse-report` uses the Strands Agents Python SDK with `BedrockModel` (Nova inference profile id from LEAD.md). Read current Strands docs for structured output before coding.
- Input: free text in Hindi, Hinglish or English. Output: `ReportFields` + `sourceQuotes` + `confidence`. Operator sees chips and can edit before it affects risk.
- Example input: *"Kashmere Gate ISBT ke bahar flyover ke neeche ek buzurg aadmi so rahe hain, kambal nahi hai, kaafi thand hai"* → `{ageGroup: elderly, gender: male, count: 1, noBlanket: true}`.
- If Bedrock fails: show "AI unavailable, fill fields by hand". No silent fallback, no fake parse. The model never sets risk, routes or beds.

---

## 9. Frontend spec

Stack: Next.js (App Router, TypeScript) with `output: "export"`, Tailwind, MapLibre GL with Amazon Location map style, Framer Motion. **Static export cannot use dynamic `[id]` routes: use query strings** (`/van?id=`, `/shelter?code=`).

Pages:
- `/` landing: today's real numbers from the latest snapshot ("Last night: 5,164 of 20,900 beds used · 248 of 383 shelters reported · updated <time>"), the problem in two lines, button **Watch a simulated night**.
- `/control` control room (the video's main screen, designed for 1440 px):
  - Top banner: `SIMULATED NIGHT · seed 7 · 60× speed` + real-data timestamp + live feels-like temperature.
  - Map: vans (moving icons along routes), reports as dots coloured by risk, shelters as pins sized by free beds (grey if stale/unknown), medical alerts pulsing red.
  - Left: queue sorted by risk with chips and "why"; medical alerts pinned on top with "Call 102/112".
  - Right: van cards (onboard / capacity / next stop / ETA) and metrics card **Raahat vs baseline** (high-risk reached, median minutes, unreached).
  - Timeline scrubber 22:00 → 04:00.
- `/van?id=` (P1) phone view, `/shelter?code=` (P1) caretaker view, `/report` (P1).
- Design: night palette (deep navy `#0B1426`, ink `#E8EDF5`, warm amber `#F4A63A` for shelters/warmth, risk scale cool-to-red), large type, AA contrast, every panel with empty/loading/error states. Every number comes from API data.

**Design system with UI UX Pro Max (Frontend agent, before writing any component, ~15 min):**
```bash
python3 .claude/skills/ui-ux-pro-max/scripts/search.py "emergency operations control room dashboard, dark night mode, real-time map, high-density data, public service" \
  --design-system --persist -p "Raahat" --density 8 --motion 3 --variance 3 --tokens css --preview
python3 .claude/skills/ui-ux-pro-max/scripts/search.py "mobile field crew task app, large tap targets, one-handed, low light" \
  --design-system --persist -p "Raahat" --page "van"
```
This writes `design-system/raahat/MASTER.md` (+ page overrides, CSS tokens, `preview.html`). Rules: keep the palette above as brand colours and merge the generated tokens around them; MASTER.md is the single source for type scale, spacing, radius and component states; page overrides only for `/van` and `/shelter`. Check flags first with `search.py --help` (flag names may differ by version). Commit `design-system/` and paste `preview.html` screenshots in the Frontend log. Then run the skill's checklist on every screen: contrast, focus states, touch targets ≥ 44 px, no layout shift, readable at 1440 px video frame and 390 px phone.

---

