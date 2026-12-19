# Raahat · Delhi winter rescue

Raahat helps dispatchers decide **who needs help first, which van to send, and where to find a suitable bed** before Delhi’s night shift ends at 4 AM.

![Raahat’s local control room at 1:40 AM showing the priority queue, van routes across Delhi, shelter locations and the dispatch comparison](docs/dispatch.png)

## How it works

Raahat combines [Delhi Shelter Board occupancy data](https://www.delhishelterboard.in/occupancy-report/) with simulated rescue calls. It flags medical emergencies, merges likely duplicates and ranks pickups by cold exposure and waiting time.

The planner routes 13 vans using Google OR-Tools. It checks seat limits, shelter eligibility and the 4 AM deadline. When a caretaker marks a shelter full, Raahat updates the routes and shows crews their next stop.

Across [20 simulated nights](bench/results.md), Raahat left **39% fewer people unreached by 4 AM** than oldest-first dispatch, averaging 19.0 versus 31.2 per night. Both strategies used the same calls, estimated travel times and an assumed 5°C.

## AWS usage

**Tested locally with AWS SAM CLI.** The API Lambda returned a snapshot of 383 shelters. The containerized planner Lambda processed 69 simulated reports and assigned 54 in the 1:40 AM replay.

The [SAM template](template.yaml) defines API Gateway for dashboard requests and WebSocket updates, DynamoDB for dispatch state, S3 for shelter snapshots and EventBridge for replanning. Cloud deployment remains unverified.
