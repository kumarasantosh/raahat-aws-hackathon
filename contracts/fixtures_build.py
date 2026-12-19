"""Rebuild the small transport fixtures with the same dispatch functions."""

import json
from pathlib import Path
from datetime import timedelta
from contracts.schema import Shelter, Van
from engine import read
from planner import plan, check, estimate_beds
from planner.weights import km
from simulator import START, generate


def save(name, data):
    def dump(o):
        return o.model_dump()

    Path("contracts/fixtures", name + ".json").write_text(
        json.dumps(data, default=dump, ensure_ascii=False, indent=2) + "\n"
    )


reports = generate(7)[:40]
vans = [Van(**v) for v in read("vans")[:5]]
sites = sorted(
    [Shelter(**s) for s in read("shelters") if s["lat"]],
    key=lambda s: min(
        km(s, r)
        for r in reports
        if r.text.startswith(("Kashmere Gate", "Old Delhi", "Nizamuddin"))
    ),
)[:30]
beds = estimate_beds(sites, read("history"), updated=read("snapshot")["updatedAt"])
args = vans, reports, beds, sites
p = plan(START + timedelta(hours=2), *args, None, 5, None, fast=True)
assert not check(p, *args)
save("night_small", dict(vans=vans, reports=reports, seed=7))
save("shelters_small", sites)
save("beds_small", beds)
save("plan_small", p)
save(
    "parse_report_response",
    dict(
        fields=reports[0].model_copy(deep=True).fields,
        sourceQuotes=[reports[0].text],
        confidence=0.8,
    ),
)
