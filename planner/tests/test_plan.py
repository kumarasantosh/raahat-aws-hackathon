from datetime import datetime, timedelta

from contracts.schema import Report, Shelter, Van
from planner import baseline, check, dedup, estimate_beds, plan, risk

N = datetime.fromisoformat("2026-12-20T03:40:00+05:30")
V = Van(vanId="v", cluster="old", agency="a", lat=28.6, lng=77.2, status="idle")


def report(i=0, **fields):
    return Report(
        rid=str(i),
        lat=28.6 + i * 0.001,
        lng=77.2,
        t=N.isoformat(),
        fields=fields,
        text="",
        simulated=True,
    )


def shelter(tag="general", capacity=10):
    return Shelter(
        code=tag,
        name=tag,
        type=tag,
        tags=[tag],
        capacity=capacity,
        lat=28.61,
        lng=77.2,
        geocodeConfidence=None,
        lastNightOccupancy=0,
        reportedLastNight=True,
    )


def solve(reports, shelters, vans=None, prev=None):
    args = (vans or [V], reports, estimate_beds(shelters), shelters)
    p = plan(N, *args, None, 5, prev, fast=True)
    assert not check(p, *args)
    return p


def test_triage():
    assert risk(report(), N, 5) == 0.8
    assert risk(report(ageGroup="child", wet=True), N, 5) > 2
    assert risk(report(), N + timedelta(hours=4), 5) == 1.6


def test_dedup():
    assert dedup([report(), report(count=2)])[0].fields.count == 2
    assert len(dedup([report(), report(1)])) == 2


def test_medical():
    assert "112" in solve([report(unresponsive=True)], [shelter()]).reasons["0"]


def test_constraints():
    assert solve([report(gender="female")], [shelter()]).dropped == ["0"]
    assert solve([report(count=7)], [shelter("family")]).dropped == ["0"]
    assert solve([report(count=2)], [shelter("family", 1)]).dropped == ["0"]
    assert solve([report(ageGroup="child")], [shelter("family")]).assignments == {
        "0": "family"
    }


def test_scarcity():
    rs = [report(), report(1, wet=True)]
    assert solve(rs, [shelter(capacity=1)]).dropped == ["0"]
    assert baseline(
        N, [V], rs, estimate_beds([shelter(capacity=1)]), [shelter()], None
    ).dropped == ["1"]


def test_stable():
    p = solve([report(1)], [shelter()])
    q = solve([report(), report(1)], [shelter()], prev=p)
    assert q.routes[0].stops[0].ref == "1"


def test_history():
    s = shelter()
    s.reportedLastNight = False
    assert estimate_beds([s])[0].confidence == "unknown"
    assert estimate_beds([s], history={s.code: [1, 4, 9]})[0].freeEstimate == 6


def test_end():
    assert not plan(
        N.replace(hour=4),
        [V],
        [report()],
        estimate_beds([shelter()]),
        [shelter()],
        None,
        5,
    ).assignments


def test_full():
    rs = [report(i) for i in range(150)]
    vs = [V.model_copy(update={"vanId": str(i)}) for i in range(13)]
    ss = [
        shelter().model_copy(update={"code": str(i), "lat": 28.6 + i * 0.0005})
        for i in range(350)
    ]
    now = N.replace(hour=1)
    for r in rs:
        r.t = now.isoformat()
    args = (vs, rs, estimate_beds(ss), ss)
    p = plan(now, *args, None, 5)
    assert p.assignments and p.solveMs < 8000
    assert not check(p, *args)


def test_routing_prefers_high_risk_before_cutoff():
    now = N.replace(minute=54)
    rs = [report(), report(1, wet=True)]
    ss = [shelter()]
    args = ([V], rs, estimate_beds(ss), ss)
    p = plan(now, *args, lambda a, b: 1, 5, fast=True)
    assert p.dropped == ["0"]
    assert not check(p, *args)


def test_review_merged_gender():
    rs = [report(), report(gender="female")]
    rs[1].rid = "2"
    p = solve(rs, [shelter("women")])
    assert p.assignments == {"0": "women"}


def test_checker_detects_tampering():
    rs = [report()]
    ss = [shelter()]
    p = solve(rs, ss)
    p.routes[0].stops[0].people = 2
    p.routes[0].stops[1].people = 2
    assert check(p, [V], rs, estimate_beds(ss), ss)


def test_onboard_gets_drop_only():
    v = V.model_copy(update={"onboard": ["0"]})
    r = report()
    r.status = "picked"
    p = solve([r], [shelter()], [v])
    assert [stop.type for stop in p.routes[0].stops] == ["drop"]
