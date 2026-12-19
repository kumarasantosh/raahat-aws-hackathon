# Local Delhi street routing

Run `./scripts/roads.sh` from the repository root. On macOS install the Docker CLI and Colima first. The script uses the dedicated raahat profile shared with SAM. On Linux it uses the current Docker daemon. First startup downloads the OSRM v6 car routing image and the [Delhi NCT extract](https://download.openstreetmap.fr/extracts/asia/india/) supplied by OpenStreetMap France. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The initial graph was built from the December 19, 2026 extract. A new installation downloads the latest extract and can produce different paths.

OSRM caches a static driving graph in the Docker volume `raahat-delhi-v6`. Subsequent starts reuse the cache. Route and matrix queries use the local server at 127.0.0.1:5001. No coordinates are sent to a hosted routing provider. Travel times use the car speed profile and exclude live traffic. Pin positions and snapped road endpoints can differ. Routes near the NCT boundary may be incomplete.

To stop the server on macOS use `docker --context colima-raahat stop raahat-delhi-osrm`. On Linux use `docker stop raahat-delhi-osrm`. Rerun the setup script to resume. Stopping the shared Colima profile also stops local SAM containers.

## Run the enhanced preview

Launch run.command and choose Watch a simulated night at http://127.0.0.1:8085/. The launcher keeps Bedrock and AWS Location off. Current Delhi weather from Open-Meteo drives heuristic priority even when replaying a past minute. Hover the weather label to see the observation time. With LIVE_WEATHER=0 the assumed apparent temperature is 5°C. Local rules extract editable report fields and may miss idioms. Confirm every suggestion manually.

The board queries OSRM for driving times and paths. During playback, markers follow a road path between minute samples. The engine replans from ten-minute checkpoints. Routes represent estimated travel and can change on a new projection. No live vehicle telemetry is used. Each returned plan includes an independent feasibility check. A failed audit means the plan needs review. If the router is unavailable the board labels the fallback and uses schematic lines. The published 20-night benchmark and offline SAM invocation retain their fixed approximate scenario.

Run python -m e2e.street_audit with OSRM running, then python e2e/local_features.py with the app running, Playwright Chromium installed and network access for weather and map tiles.
