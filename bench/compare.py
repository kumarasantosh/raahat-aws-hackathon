"""Run via python -m bench.compare. No AWS traffic or network calls."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean, median, pstdev

from simulator import START, generate

from contracts.schema import Shelter, Van
from planner import HIGH, baseline, check, dedup, estimate_beds, plan, risk


def read(name):
    return json.loads((Path("data") / (name + ".json")).read_text())


def simulate(seed, dispatch):
    vans = {d["vanId"]: Van(**d) for d in read("vans")}
    shelters = [Shelter(**d) for d in read("shelters")]
    sites = {s.code: s for s in shelters}
    beds = estimate_beds(shelters, read("history"))
    capacity = {b.code: b for b in beds}
    arrivals = [
        r for r in generate(seed) if not r.fields.unresponsive and r.status != "medical"
    ]
    queue = {}
    available = {key: START for key in vans}
    high = 0
    distance = 0
    durations = []
    for minute in range(10, 361, 10):
        now = START + timedelta(minutes=minute)
        # Freeze identical cohorts for both policies. Otherwise the slower
        # policy could look better merely by merging more pending reports.
        batch = [
            r
            for r in arrivals
            if (
                now - timedelta(minutes=10) < datetime.fromisoformat(r.t) <= now
                or (minute == 10 and datetime.fromisoformat(r.t) == START)
            )
        ]
        for r in dedup(batch):
            r.clusterId = "split"
            queue[r.rid] = r
        fleet = [v for key, v in vans.items() if available[key] <= now]
        if not queue or not fleet:
            continue
        args = (fleet, list(queue.values()), beds, shelters)
        p = (
            dispatch(now, *args, None, 5, fast=True)
            if dispatch == plan
            else dispatch(now, *args, None)
        )
        errors = check(p, *args)
        if errors:
            raise RuntimeError(errors)
        distance += p.metrics.vanKm
        for route in p.routes:
            for stop in route.stops:
                if stop.type != "drop":
                    continue
                r = queue.pop(stop.ref)
                stamp = datetime.fromisoformat(r.t)
                eta = datetime.fromisoformat(stop.eta)
                high += stop.people * int(risk(r, stamp, 5) >= HIGH)
                durations.extend([(eta - stamp).total_seconds() / 60] * stop.people)
                v = vans[route.vanId]
                available[v.vanId] = eta
                code = p.assignments[r.rid]
                capacity[code].freeEstimate -= stop.people
                v.lat, v.lng = sites[code].lat, sites[code].lng
    return {
        "highRiskReached": high,
        "medianMinutesToShelter": round(median(durations), 2),
        "unreachedBefore4am": sum(r.fields.count for r in queue.values()),
        "vanKm": round(distance, 2),
    }


def compare(seed):
    return {
        "seed": seed,
        "raahat": simulate(seed, plan),
        "baseline": simulate(seed, baseline),
    }


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=4) as pool:
        runs = list(pool.map(compare, range(1, 21)))
    base = Path(__file__).parent
    base.joinpath("results.json").write_text(json.dumps(runs, indent=2) + "\n")
    lines = [
        "# Twenty simulated Delhi nights",
        "",
        "Seeds 1–20. Mean ± population standard deviation. Both policies commit complete trips in ten-minute batches and retry outstanding reports with available crews. Both use the same incoming reports, shelter constraints, deduplication within each incoming batch (fixed cohorts across policies), 5°C apparent temperature assumption, two minutes per stop and approximate travel at 25 km/h with 1.35× straight-line distance. Medical calls are excluded. High risk means a heuristic score ≥1.5 at intake. Times are per person sheltered. Short routing search uses up to ten solutions or 350 ms per batch. Results may vary near solver time limits.",
        "",
        "| Metric | Raahat | FIFO nearest free van |",
        "|---|---:|---:|",
    ]
    for metric in runs[0]["raahat"]:
        row = [metric]
        for method in ("raahat", "baseline"):
            values = [r[method][metric] for r in runs]
            row.append(f"{mean(values):.2f} ± {pstdev(values):.2f}")
        lines.append("| " + " | ".join(row) + " |")
    high = [sum(r[m]["highRiskReached"] for r in runs) for m in ("raahat", "baseline")]
    lines.extend(
        [
            "",
            f"Raahat reached {high[0]} high-risk people before 04:00 across 20 simulated nights. FIFO reached {high[1]} ({(high[0] / high[1] - 1) * 100:+.1f}% relative change for Raahat).",
            "",
            "Reproduce with `python -m bench.compare` from the repository root. Per-seed values are in [results.json](results.json).",
        ]
    )
    base.joinpath("results.md").write_text("\n".join(lines) + "\n")
