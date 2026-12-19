# Raahat · Delhi winter rescue

Raahat helps dispatchers decide **who needs help first, which van to send, and where to find a suitable bed** before Delhi’s night shift ends at 4 AM.

![Raahat homepage showing Delhi’s shelter capacity, reported occupancy and a map of shelter locations](docs/homepage.png)

## The dispatch problem

On 18 December 2026, Delhi listed **20,900 beds across 383 shelters**. Only 248 shelters [reported occupancy](https://www.delhishelterboard.in/occupancy-report/), recording 5,164 people. Subtracting that count from total capacity would overstate availability if any unreported beds were occupied.

At 1:40 AM, a dispatcher has 140 minutes left in the shift. A nearby shelter may be full, a van may have too few seats, and two callers may be describing the same person. Raahat helps the dispatcher weigh those constraints together.

## How Raahat plans a rescue

A simulated call comes in about an older man without a blanket near Kashmere Gate. Raahat suggests details from the report in Hindi, Hinglish or English. The dispatcher reviews them before confirming the call.

1. **Prioritize the call.** Cold, time spent waiting, age, wet clothing and lack of a blanket raise the priority score. If the caller says the person is unresponsive, Raahat flags an emergency and excludes the report from shelter routing.
2. **Check for duplicates.** Raahat groups reports within 75 metres and 30 minutes of one another. It keeps the largest reported group size to avoid counting people twice. An operator can split a mistaken match.
3. **Find a suitable shelter.** The planner compares up to eight nearby options that meet the group’s needs. It uses recent median occupancy when a report is missing and gives less weight to uncertain bed counts. Families travel together.
4. **Route the vans.** Google OR-Tools orders pickups and drop-offs across 13 vans, with six seats assumed per van. If time runs short, the solver gives higher-risk pickups more weight. An independent check verifies capacity, shelter eligibility and the 4 AM cutoff.
5. **Respond to changes.** If the caretaker marks the chosen shelter full, Raahat recalculates the plan. The dispatcher can open **Why?** to see the revised destination, bed estimate and arrival time, and the crew can check its next stop.

The control room shows current Delhi weather and animates the vans along [Delhi streets](docs/local-roads.md) using OpenStreetMap and OSRM.

![Raahat’s local control room at 1:40 AM showing the priority queue, van routes across Delhi, shelter locations and the dispatch comparison](docs/dispatch.png)

## Simulation results

Across [20 simulated nights](bench/results.md), Raahat left **39% fewer people unreached by 4 AM** than oldest-first dispatch, averaging 19.0 versus 31.2 per night. Both strategies used the same calls, estimated travel times and an assumed 5°C.

## AWS usage

Raahat uses **AWS SAM CLI** to run two Lambda functions locally. In the 1:40 AM simulation, the API function returned a snapshot of **383 shelters**. The containerized planner processed **69 reports** and assigned **54** to vans.

[Run the SAM verification](Verify.command) on Apple Silicon with AWS SAM CLI, Docker CLI and Colima.
