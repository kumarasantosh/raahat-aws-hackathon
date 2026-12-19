"""Independent structural checks. Stop refs always identify reports."""

from datetime import datetime, timedelta


def _review_reports(reports, start):
    """Reconstruct eligible connected components via graph traversal for auditing."""
    from math import cos, radians, sin

    records = {}
    pending = {}
    for r in reports:
        if datetime.fromisoformat(r.t) > start:
            continue
        if (
            r.status in ("open", "assigned")
            and not r.fields.unresponsive
            and r.clusterId != "split"
        ):
            pending[r.rid] = r
        else:
            records[r.rid] = r
    threshold = sin(0.075 / (2 * 6371)) ** 2
    while pending:
        key = min(pending, key=lambda k: datetime.fromisoformat(pending[k].t))
        leader = pending.pop(key).model_copy(deep=True)
        records[key] = leader
        stack = [leader]
        while stack:
            current = stack.pop()
            for rid, other in list(pending.items()):
                if abs(
                    datetime.fromisoformat(current.t) - datetime.fromisoformat(other.t)
                ) > timedelta(minutes=30):
                    continue
                a, b = radians(current.lat), radians(other.lat)
                if (
                    sin((a - b) / 2) ** 2
                    + cos(a) * cos(b) * sin(radians(current.lng - other.lng) / 2) ** 2
                    > threshold
                ):
                    continue
                stack.append(pending.pop(rid))
                leader.fields.count = max(leader.fields.count, other.fields.count)
                if other.fields.gender == "female":
                    leader.fields.gender = "female"
                if other.fields.ageGroup == "child":
                    leader.fields.ageGroup = "child"
    return records


def check(plan, vans, reports, beds, shelters):
    errors = []
    fleet = {v.vanId: v for v in vans}
    records = _review_reports(reports, datetime.fromisoformat(plan.createdAt))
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
            if eta < datetime.fromisoformat(r.t) or stop.people != f.count:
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
