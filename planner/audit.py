"""Independent structural checks. Stop refs always identify reports."""

from datetime import datetime, timedelta


def check(plan, vans, reports, beds, shelters):
    errors = []
    fleet = {v.vanId: v for v in vans}
    records = {r.rid: r for r in reports}
    sites = {s.code: s for s in shelters}
    free = {b.code: b.freeEstimate for b in beds}
    seen = set()
    served = set()
    start = datetime.fromisoformat(plan.createdAt)
    end = start.replace(hour=4, minute=0, second=0, microsecond=0) + timedelta(
        days=int(start.hour >= 22)
    )
    vehicles = set()
    for route in plan.routes:
        v = fleet.get(route.vanId)
        if not v or v.status == "offline" or route.vanId in vehicles:
            errors.append("Invalid van")
            continue
        vehicles.add(v.vanId)
        active = {rid: records[rid].fields.count for rid in v.onboard if rid in records}
        last = start
        if sum(active.values()) > v.capacity:
            errors.append("Over capacity")
        for stop in route.stops:
            key = stop.ref
            r = records.get(key)
            eta = datetime.fromisoformat(stop.eta)
            if eta < last or eta > end:
                errors.append("Outside time window")
            last = eta
            if (
                not r
                or r.fields.unresponsive
                or r.status in ("medical", "not_found", "dropped")
            ):
                errors.append("Invalid report")
                continue
            f = r.fields
            if eta < datetime.fromisoformat(r.t) or stop.people < f.count:
                errors.append("Invalid time or count")
            if stop.type == "pickup":
                if key in active or key in seen or key in served:
                    errors.append("Duplicate pickup")
                active[key] = stop.people
                seen.add(key)
                if sum(active.values()) > v.capacity:
                    errors.append("Over capacity")
            elif stop.type == "drop":
                if active.pop(key, None) != stop.people or key in served:
                    errors.append("Invalid delivery")
                served.add(key)
                code = plan.assignments.get(key)
                if code not in sites or code not in free:
                    errors.append("Missing shelter")
                    continue
                free[code] -= stop.people
                if free[code] < 0:
                    errors.append("No beds")
                allowed = {"general"}
                if f.ageGroup == "child" or f.gender == "female":
                    allowed = {"women", "family", "children"}
                if stop.people > 1:
                    allowed = {"family"}
                if not allowed.intersection(sites[code].tags):
                    errors.append("Incompatible shelter")
            else:
                errors.append("Unexpected stop")
        if active:
            errors.append("Unfinished delivery")
    if set(plan.assignments) != served or served.intersection(plan.dropped):
        errors.append("Assignments mismatch")
    return errors
