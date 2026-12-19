from datetime import datetime, timedelta
from hashlib import sha256
from math import ceil
from statistics import median
from time import perf_counter

from contracts.schema import Metrics, Plan, Route, Stop

from .audit import check
from .routing import assign, route
from .weights import HIGH, compatible, dedup, estimate_beds, km, risk

__all__ = ["HIGH", "baseline", "check", "dedup", "estimate_beds", "plan", "risk"]


def baseline(now, vans, reports, beds, shelters, travel=None):
    return _dispatch(now, vans, reports, beds, shelters, travel, 5, None, False, True)


def plan(
    now, vans, reports, beds, shelters, travel=None, weather=5, prev=None, *, fast=False
):
    return _dispatch(
        now, vans, reports, beds, shelters, travel, weather, prev, fast, False
    )


def _dispatch(now, vans, reports, beds, shelters, travel, weather, prev, fast, fifo):
    start = perf_counter()
    end = now.replace(hour=4, minute=0, second=0, microsecond=0) + timedelta(
        days=int(now.hour >= 22)
    )
    horizon = max(0, int((end - now).total_seconds() // 60))

    def minutes(a, b):
        return ceil(travel(a, b) if travel else km(a, b) * 1.35 * 60 / 25)

    ss = [s for s in shelters if s.lat is not None and s.lng is not None]
    free = {b.code: b.freeEstimate for b in beds}
    confidence = {b.code: b.confidence for b in beds}
    vans = [v for v in vans if v.status != "offline"]
    paths = {v.vanId: Route(vanId=v.vanId, stops=[]) for v in vans}
    locations = {v.vanId: v for v in vans}
    elapsed = {v.vanId: 0 for v in vans}
    onboard = {rid: v for v in vans for rid in v.onboard}
    rs = dedup(
        [
            r
            for r in reports
            if r.status not in ("not_found", "dropped")
            and datetime.fromisoformat(r.t) <= now
        ]
    )
    scores = {r.rid: risk(r, now, weather) for r in rs}
    assigned = {}
    reasons = {}
    waiting = []
    trip = []
    distances = []

    def append(v, r, kind, committed_eta=None):
        key = v.vanId
        s = assigned[r.rid]
        target = r if kind == "pickup" else s
        distances.append(1.35 * km(locations[key], target))
        elapsed[key] += minutes(locations[key], target) + 2
        locations[key] = target
        if committed_eta:
            elapsed[key] = ceil((committed_eta - now).total_seconds() / 60)
        eta = now + timedelta(minutes=elapsed[key])
        paths[key].stops.append(
            Stop(type=kind, ref=r.rid, eta=eta.isoformat(), people=r.fields.count)
        )
        if kind == "drop":
            trip.append((eta - datetime.fromisoformat(r.t)).total_seconds() / 60)
        if kind == "pickup" or r.rid in onboard:
            f = r.fields
            factors = ", ".join(
                x
                for x in [
                    f.ageGroup,
                    "wet" if f.wet else "",
                    "no blanket" if f.noBlanket else "",
                    f"{weather:g}°C feels-like",
                ]
                if x
            )
            reasons[r.rid] = (
                f"Van {key} · stop {len(paths[key].stops)} · ETA {eta:%H:%M}. {s.name} ({confidence[s.code]}, {free[s.code]} free before reservation), {minutes(r, s)} min from pickup. Heuristic {scores[r.rid]:.2f} · {factors}."
            )

    # Reserve the rest of trips already in progress. Recomputing travel
    # from an interpolated position repeatedly charges handling time.
    if prev:
        index = {r.rid: r for r in rs}
        sites = {s.code: s for s in ss}
        for old in prev.routes:
            for stop in old.stops:
                v = onboard.get(stop.ref)
                r = index.get(stop.ref)
                s = sites.get(prev.assignments.get(stop.ref))
                eta = datetime.fromisoformat(stop.eta)
                if (
                    stop.type == "drop"
                    and v
                    and v.vanId == old.vanId
                    and r
                    and s
                    and not r.fields.unresponsive
                    and r.status != "medical"
                    and compatible(r, s)
                    and free.get(s.code, 0) >= r.fields.count
                    and now < eta <= end
                    and elapsed[v.vanId] < (eta - now).total_seconds() / 60
                ):
                    assigned[r.rid] = s
                    append(v, r, "drop", eta)
                    free[s.code] -= r.fields.count
    for r in rs:
        if r.rid in assigned:
            continue
        if r.fields.unresponsive or r.status == "medical":
            reasons[r.rid] = "Call 102 / 112 now"
        elif r.rid in onboard:
            v = onboard[r.rid]
            possible = [
                s
                for s in ss
                if free.get(s.code, 0) >= r.fields.count
                and compatible(r, s)
                and elapsed[v.vanId] + minutes(locations[v.vanId], s) + 2 <= horizon
            ]
            if possible:
                s = min(possible, key=lambda s: minutes(locations[v.vanId], s))
                assigned[r.rid] = s
                append(v, r, "drop")
                free[s.code] -= r.fields.count
            else:
                reasons[r.rid] = (
                    "Onboard without feasible drop. Contact crew immediately."
                )
        elif r.status == "picked":
            reasons[r.rid] = "Confirm crew and onboard status."
        else:
            waiting.append(r)
    # Keep occupied vehicles on their existing deliveries for this planning cycle.
    available = [v for v in vans if v.status != "full" and not v.onboard]
    status = "FIFO" if fifo else "IDLE"
    if waiting and available and horizon:
        if not fifo:
            assigned.update(
                assign(waiting, ss, free, confidence, minutes, scores, available)
            )
            pairs = sorted(
                [r for r in waiting if r.rid in assigned], key=lambda r: scores[r.rid]
            )
            commit = (
                {
                    p.vanId: p.stops[0].ref
                    for p in prev.routes
                    if p.stops and p.stops[0].type == "pickup"
                }
                if prev
                else {}
            )
            events = (
                route(
                    available, pairs, assigned, minutes, horizon, scores, commit, fast
                )
                if pairs
                else []
            )
            status = "ROUTING" if events is not None else "GREEDY_TIMEOUT"
            for event in events or []:
                append(*event)
        if fifo or status == "GREEDY_TIMEOUT":
            order = waiting if fifo else sorted(waiting, key=lambda r: -scores[r.rid])
            for r in order:
                valid = [
                    s
                    for s in ss
                    if free.get(s.code, 0) >= r.fields.count and compatible(r, s)
                ]
                if not valid:
                    continue
                s = min(valid, key=lambda s: minutes(r, s))

                def arrival(v, r=r):
                    return elapsed[v.vanId] + minutes(locations[v.vanId], r)

                fleet = [
                    v
                    for v in available
                    if v.capacity >= r.fields.count
                    and arrival(v) + minutes(r, s) + 4 <= horizon
                ]
                if not fleet:
                    continue
                v = min(fleet, key=lambda v: (elapsed[v.vanId], arrival(v)))
                assigned[r.rid] = s
                append(v, r, "pickup")
                append(v, r, "drop")
                free[s.code] -= r.fields.count
    assignments = {
        stop.ref: assigned[stop.ref].code
        for p in paths.values()
        for stop in p.stops
        if stop.type == "drop"
    }
    missed = [r for r in waiting if r.rid not in assignments]
    for r in missed:
        reasons[r.rid] = "No compatible bed, seat or route available by 04:00."
    metrics = Metrics(
        openReports=len(waiting),
        highRiskOpen=sum(scores[r.rid] >= HIGH for r in waiting),
        peopleSheltered=sum(r.fields.count for r in rs if r.rid in assignments),
        medianMinutesToShelter=round(median(trip), 1) if trip else None,
        unreachedBefore4am=sum(r.fields.count for r in missed),
        vanKm=round(sum(distances), 2),
    )
    return Plan(
        planId=sha256(
            (now.isoformat() + str(paths) + str(assignments)).encode()
        ).hexdigest()[:16],
        nightId=str((end - timedelta(days=1)).date()),
        createdAt=now.isoformat(),
        routes=list(paths.values()),
        assignments=assignments,
        dropped=[r.rid for r in missed],
        reasons=reasons,
        metrics=metrics,
        solveMs=round((perf_counter() - start) * 1000),
        solverStatus=status + (" approx" if travel is None else ""),
    )
