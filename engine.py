"""Seekable simulated nights. Past dispatches use deterministic 10-minute checkpoints."""

import json
from copy import deepcopy
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path

from contracts.schema import Report, Shelter, Van
from planner import baseline, dedup, estimate_beds, plan, risk
from simulator import START, generate


def read(name):
    return json.loads((Path(__file__).parent / "data" / f"{name}.json").read_text())


def at(minute):
    return START + timedelta(minutes=minute)


@lru_cache(64)
def history(seed, minute, encoded, temp, streets=False):
    if not minute:
        return [Van(**v) for v in read("vans")], {}, {}, None
    start = minute - 10
    vans, done, used, prior = deepcopy(
        history(
            seed,
            start,
            json.dumps([e for e in json.loads(encoded) if e["minute"] < start]),
            temp,
            streets,
        )
    )
    shelters = [Shelter(**s) for s in read("shelters")]
    bycode = {s.code: s for s in shelters}
    reports, beds = inputs(seed, start, json.loads(encoded), shelters, done, used, temp)
    index = {r.rid: r for r in reports}
    crew(vans, reports, json.loads(encoded), start)
    road = None
    if streets:
        from backend.streets import Roads

        road = Roads(seed)
        road.prepare([*vans, *reports, *shelters])
    past = plan(at(start), vans, reports, beds, shelters, road, temp, prior, fast=True)
    advance(vans, past, index, bycode, done, used, start, minute, road)
    return vans, done, used, past


def advance(vans, past, index, bycode, done, used, start, minute, router=None):
    for route in past.routes:
        van = next(v for v in vans if v.vanId == route.vanId)
        depart = at(start)
        for stop in route.stops:
            code = past.assignments[stop.ref]
            target = index[stop.ref] if stop.type == "pickup" else bycode[code]
            eta = datetime.fromisoformat(stop.eta)
            if eta > at(minute):
                fraction = (at(minute) - depart) / (eta - depart)
                if router is not None:
                    van.lng, van.lat = router.position(van, target, fraction)
                    break
                van.lat += (target.lat - van.lat) * fraction
                van.lng += (target.lng - van.lng) * fraction
                break
            van.lat, van.lng = target.lat, target.lng
            depart = eta
            if stop.type == "pickup":
                van.onboard.append(stop.ref)
            elif stop.type == "drop":
                van.onboard.remove(stop.ref)
                done[stop.ref] = (
                    code,
                    (eta - START).total_seconds() / 60,
                    index[stop.ref].fields.count,
                )
                used[code] = used.get(code, 0) + index[stop.ref].fields.count


def crew(vans, reports, events, minute):
    index = {r.rid: r for r in reports}
    for v in vans:
        v.onboard = [rid for rid in v.onboard if rid in index]
        for rid in v.onboard:
            index[rid].status = "picked"
    for e in events:
        if e["minute"] > minute or e["type"] != "picked":
            continue
        v = next((v for v in vans if v.vanId == e["vanId"]), None)
        r = index.get(e["rid"])
        if (
            r
            and v
            and r.status == "open"
            and sum(index[x].fields.count for x in v.onboard) + r.fields.count
            <= v.capacity
        ):
            v.onboard.append(r.rid)
            r.status = "picked"


def inputs(seed, minute, events, shelters, done, used, temp):
    now = at(minute)
    reports = {r.rid: r for r in generate(seed) if datetime.fromisoformat(r.t) <= now}
    overrides = {}
    for i, e in enumerate(events):
        if e["minute"] > minute:
            continue
        kind = e["type"]
        if kind == "report":
            rid = f"M{i + 1}"
            reports[rid] = Report(
                rid=rid,
                t=at(e["minute"]).isoformat(),
                simulated=True,
                **{k: e[k] for k in ("fields", "text", "lat", "lng")},
            )
        elif kind == "bed":
            overrides[e["code"]] = e
        elif e.get("rid") in reports:
            r = reports[e["rid"]]
            if kind == "split":
                r.clusterId = "split"
            elif kind in ("dropped", "not_found"):
                r.status = kind
                if (
                    kind == "dropped"
                    and r.rid not in done
                    and not r.fields.unresponsive
                    and e.get("code")
                ):
                    code = e["code"]
                    done[r.rid] = (code, e["minute"], r.fields.count)
                    used[code] = used.get(code, 0) + r.fields.count
    beds = estimate_beds(shelters, read("history"), used, read("snapshot")["updatedAt"])
    for b, s in zip(beds, shelters):
        if b.code in overrides:
            e = overrides[b.code]
            taken = sum(
                count
                for code, m, count in done.values()
                if code == b.code and m > e["minute"]
            )
            b.freeEstimate = max(0, min(e["free"], s.capacity) - taken)
            b.source = "caretaker"
            b.confidence = "reported"
            b.lastUpdate = at(e["minute"]).isoformat()
    for r in reports.values():
        if r.rid in done:
            r.status = "dropped"
        if r.fields.unresponsive:
            r.status = "medical"
    active = dedup(
        [r for r in reports.values() if r.status not in ("dropped", "not_found")]
    )
    for r in active:
        r.risk = risk(r, now, temp)
    return active, beds


def snapshot(seed, minute, events, travel=None, temp=5, shelters=None):
    minute = int(minute)
    now = at(minute)
    if shelters is None:
        shelters = [Shelter(**s) for s in read("shelters")]
    vans, done, used, prior = deepcopy(
        history(
            seed,
            minute // 10 * 10,
            json.dumps([e for e in events if e["minute"] < minute // 10 * 10]),
            temp,
            hasattr(travel, "prepare"),
        )
    )
    start = minute // 10 * 10
    if start != minute:
        previous, priorbeds = inputs(seed, start, events, shelters, done, used, temp)
        crew(vans, previous, events, start)
        road = travel if hasattr(travel, "prepare") else None
        if road:
            road.prepare([*vans, *previous, *shelters])
        prior = plan(
            at(start), vans, previous, priorbeds, shelters, road, temp, prior, fast=True
        )
        advance(
            vans,
            prior,
            {r.rid: r for r in previous},
            {s.code: s for s in shelters},
            done,
            used,
            start,
            minute,
            travel if hasattr(travel, "position") else None,
        )
    reports, beds = inputs(seed, minute, events, shelters, done, used, temp)
    crew(vans, reports, events, minute)
    if hasattr(travel, "prepare"):
        travel.prepare([*vans, *reports, *shelters])
    args = now, vans, reports, beds, shelters, travel
    p = plan(*args, temp, prior, fast=True)
    base = baseline(*args)
    index = {r.rid: r for r in reports}

    def compare(q):
        return {
            "high": sum(
                index[r].fields.count for r in q.assignments if index[r].risk >= 1.5
            ),
            "minutes": q.metrics.medianMinutesToShelter or 0,
            "left": q.metrics.unreachedBefore4am,
            "km": q.metrics.vanKm,
        }

    p.metrics.baseline = compare(base)
    for rid in p.assignments:
        if index[rid].status == "open":
            index[rid].status = "assigned"
    for route in p.routes:
        v = next(v for v in vans if v.vanId == route.vanId)
        if route.stops:
            v.status = "enroute"
    # Independent audit of the plan that will be shown (seats, eligibility,
    # precedence, bed limits, 4 AM cutoff). Exposed so the UI can display it.
    from planner import check

    errors = check(p, vans, reports, beds, shelters)
    return dict(
        audit={"ok": not errors, "errors": errors[:3]},
        plan=p.model_dump(),
        minute=minute,
        seed=seed,
        temp=temp,
        approx=travel is None,
        projected=compare(p),
        completed=sum(used.values()),
        **{
            k: [x.model_dump() for x in xs]
            for k, xs in [
                ("shelters", shelters),
                ("vans", vans),
                ("reports", reports),
                ("beds", beds),
            ]
        },
    )
