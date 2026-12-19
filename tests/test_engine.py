from engine import snapshot


def test_timeline():
    a = snapshot(7, 0, [])
    b = snapshot(7, 220, [])
    assert len(a["reports"]) < len(b["reports"])
    assert all(r["simulated"] for r in b["reports"])
    assert b["plan"]["metrics"]["peopleSheltered"] > 0
    assert b["plan"]["assignments"]
    code = next(iter(b["plan"]["assignments"].values()))
    c = snapshot(7, 220, [{"type": "bed", "code": code, "free": 0, "minute": 220}])
    assert code not in c["plan"]["assignments"].values()
    assert next(x for x in c["beds"] if x["code"] == code)["freeEstimate"] == 0
    d = snapshot(
        7,
        220,
        [
            {
                "type": "report",
                "fields": {"unresponsive": True},
                "lat": 28.6,
                "lng": 77.2,
                "text": "medical",
                "minute": 220,
            }
        ],
    )
    assert any(
        r["text"] == "medical" and r["status"] == "medical" for r in d["reports"]
    )


def test_final_minutes_have_feasible_deliveries():
    from planner import check
    from contracts.schema import Plan, Van, Report, BedState, Shelter

    for minute in [350, 355, 358, 359, 360]:
        d = snapshot(7, minute, [])
        assert not check(
            Plan(**d["plan"]),
            *[
                list(map(cls.model_validate, d[k]))
                for k, cls in (
                    ("vans", Van),
                    ("reports", Report),
                    ("beds", BedState),
                    ("shelters", Shelter),
                )
            ],
        )


def test_crew_drop_consumes_bed():
    d = snapshot(7, 220, [])
    route = next(
        r for r in d["plan"]["routes"] if r["stops"] and r["stops"][0]["type"] == "drop"
    )
    stop = route["stops"][0]
    code = d["plan"]["assignments"][stop["ref"]]
    updated = snapshot(
        7,
        220,
        [
            {
                "type": "dropped",
                "rid": stop["ref"],
                "vanId": route["vanId"],
                "minute": 220,
                "code": code,
            }
        ],
    )
    assert updated["completed"] == d["completed"] + stop["people"]

    def free(x):
        return next(b["freeEstimate"] for b in x["beds"] if b["code"] == code)

    assert free(updated) == free(d) - stop["people"]
