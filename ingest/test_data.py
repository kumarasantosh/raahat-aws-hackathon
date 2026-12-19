import json

import pytest

from contracts.schema import Shelter, Van
from ingest import DATA, parse, totals
from simulator import generate


def load(name):
    return json.loads((DATA / f"{name}.json").read_text())


def test_snapshot():
    shelters = [Shelter(**s) for s in load("shelters")]
    assert len({s.code for s in shelters}) == len(shelters)
    for key, value in totals(shelters).items():
        assert value == load("snapshot")[key]
    assert sum(s.lat is not None for s in shelters) > len(shelters) * 0.8
    assert len([Van(**v) for v in load("vans")]) == 13


def test_layout_change():
    with pytest.raises(ValueError):
        parse("<html>missing</html>")


def test_night():
    rows = generate(7)
    assert rows == generate(7) != generate(9)
    assert rows == sorted(rows, key=lambda r: r.t)
    assert all(r.simulated and "2026-12-19T22" <= r.t < "2026-12-20T04" for r in rows)
    assert any(r.fields.unresponsive for r in rows)


def test_geo_guardrails():
    from unittest.mock import Mock

    from ingest.places import geocode

    client = Mock()
    rows = [Shelter(**s) for s in load("shelters")[:3]]
    client.geocode.side_effect = [
        {"ResultItems": [{"Position": p, "MatchScores": {"Overall": score}}]}
        for p, score in [([77.225, 28.64], 0.9), ([72, 25], 1), ([77.2, 28.6], 0.1)]
    ]
    geocode(rows, client)
    assert [r.geocodeConfidence for r in rows] == [0.9, 0.2, 0.2]
