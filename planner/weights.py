"""Dispatch heuristics, not a medical assessment."""

from datetime import datetime, timedelta
from math import asin, ceil, cos, radians, sin, sqrt
from statistics import median

from contracts.schema import BedState

HIGH = 1.5


def risk(report, now, temp):
    f = report.fields
    base = 1 if temp <= 2 else 0.8 if temp <= 5 else 0.5 if temp <= 10 else 0.2
    exposure = 1 + min(
        1, max(0, (now - datetime.fromisoformat(report.t)).total_seconds() / 7200)
    )
    return round(
        base
        * exposure
        * {"elderly": 1.6, "child": 1.8}.get(f.ageGroup, 1)
        * (1.4 if f.noBlanket else 1)
        * (1.5 if f.wet else 1)
        * (1 + 0.1 * (f.count - 1)),
        4,
    )


def km(a, b):
    x, y = radians(a.lat), radians(b.lat)
    return 12742 * asin(
        sqrt(
            sin((x - y) / 2) ** 2
            + cos(x) * cos(y) * sin(radians(a.lng - b.lng) / 2) ** 2
        )
    )


def dedup(reports):
    """Space-time DBSCAN with min_samples=1, via connected components."""
    rs = sorted(reports, key=lambda r: datetime.fromisoformat(r.t))
    roots = list(range(len(rs)))

    def root(i):
        while roots[i] != i:
            i = roots[i]
        return i

    def isolated(r):
        return (
            r.clusterId == "split"
            or r.fields.unresponsive
            or r.status not in ("open", "assigned")
        )

    for i, a in enumerate(rs):
        if isolated(a):
            continue
        for j in range(i - 1, -1, -1):
            b = rs[j]
            if datetime.fromisoformat(a.t) - datetime.fromisoformat(b.t) > timedelta(
                minutes=30
            ):
                break
            if not isolated(b) and km(a, b) <= 0.075:
                x, y = root(i), root(j)
                roots[max(x, y)] = min(x, y)
    groups = {}
    for i, r in enumerate(rs):
        primary = groups.setdefault(root(i), r.model_copy(deep=True))
        if i != root(i):
            f, g = primary.fields, r.fields
            f.count = max(f.count, g.count)
            f.noBlanket |= g.noBlanket
            f.wet |= g.wet
            if g.gender == "female":
                f.gender = g.gender
            if g.ageGroup == "child" or (
                g.ageGroup == "elderly" and f.ageGroup != "child"
            ):
                f.ageGroup = g.ageGroup
            primary.clusterId = primary.rid
    return list(groups.values())


def estimate_beds(shelters, history=None, assigned=None, updated=""):
    beds = []
    for s in shelters:
        values = (history or {}).get(s.code, [])[-7:]
        if s.reportedLastNight and s.lastNightOccupancy is not None:
            used, confidence = s.lastNightOccupancy, "reported"
        elif values:
            used, confidence = ceil(median(values)), "stale"
        else:
            used, confidence = 0, "unknown"
        beds.append(
            BedState(
                code=s.code,
                freeEstimate=max(
                    0, s.capacity - used - (assigned or {}).get(s.code, 0)
                ),
                confidence=confidence,
                lastUpdate=updated,
                source="dusib",
            )
        )
    return beds


def compatible(r, s):
    f = r.fields
    if f.count > 1:
        return "family" in s.tags
    if f.ageGroup == "child" or f.gender == "female":
        return bool({"women", "family", "children"} & set(s.tags))
    return "general" in s.tags
