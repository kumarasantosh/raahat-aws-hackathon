"""Read only public shelter columns. Never persist the raw page or contact popups."""

import csv
import os
import re
from datetime import UTC, datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from contracts.schema import Shelter

DATA = Path(__file__).resolve().parents[1] / "data"
SOURCE = "https://www.delhishelterboard.in/occupancy-report/"


def overrides(kind):
    with (DATA / f"{kind}_overrides.csv").open() as f:
        return {r["code"]: r for r in csv.DictReader(f)}


def tags(name):
    kinds = {
        "women": r"ladies|women|female",
        "family": "family",
        "children": "children",
        "handicapped": "handicapped",
        "deaddiction": r"de-?addiction|drug",
    }
    result = [tag for tag, p in kinds.items() if re.search(p, name, re.IGNORECASE)] or [
        "general"
    ]
    if re.search(r"hospital|aiims", name, re.IGNORECASE):
        result.append("hospital_adjacent")
    return result


def totals(rows):
    return {
        "locations": len(rows),
        "capacity": sum(s.capacity for s in rows),
        "occupied": sum(s.lastNightOccupancy or 0 for s in rows),
        "reporting": sum(s.reportedLastNight for s in rows),
    }


def parse(html, updated=None):
    doc = BeautifulSoup(html, "html.parser")
    summary = doc.select_one("#smry_final2")
    if not summary:
        raise ValueError("Missing DUSIB summary")
    last = summary.find_all("tr")[-1].find_all("td")
    expected = [int(last[i].get_text(strip=True)) for i in (1, 2, 4, 6)]
    night = (
        datetime.strptime(doc.tr.find_all("td")[-1].get_text(strip=True), "%d/%m/%Y")
        .date()
        .isoformat()
    )
    geo = overrides("geocode")
    custom = overrides("tag")
    rows = []
    history = {}
    kind = None
    for tr in doc.find_all("tr"):
        c = tr.find_all("td", recursive=False)
        if len(c) == 1 and c[0].get("colspan") == "18":
            kind = c[0].get_text(strip=True)
        if len(c) != 18 or not c[2].a:
            continue
        code = c[1].get_text(strip=True)
        name = " ".join(c[2].a.get_text().split())
        if re.search(r"\d{10}", name):
            raise ValueError("Unexpected phone number")
        values = [
            None if n.get_text(strip=True) == "NA" else int(n.get_text(strip=True))
            for n in c[5::2]
        ]
        history[code] = [n for n in values if n is not None]
        g = geo.get(code, {})
        group = custom[code]["tags"].split() if code in custom else tags(name)
        rows.append(
            Shelter(
                code=code,
                name=name,
                type=kind,
                tags=group,
                capacity=int(c[3].get_text(strip=True)),
                lat=g.get("lat"),
                lng=g.get("lng"),
                geocodeConfidence=g.get("confidence"),
                lastNightOccupancy=values[-1],
                reportedLastNight=values[-1] is not None,
            )
        )
    actual = totals(rows)
    if len(history) != len(rows) or list(actual.values()) != expected or not rows:
        raise ValueError(
            f"Inconsistent shelter totals {actual} expected {expected} unique {len(history)}"
        )
    return (
        rows,
        history,
        dict(
            updatedAt=updated or datetime.now(UTC).isoformat(),
            night=night,
            source=SOURCE,
            **actual,
        ),
    )


def fetch():
    req = Request(
        SOURCE,
        headers={"User-Agent": "Raahat-Hackathon/1.0 (twice daily occupancy snapshot)"},
    )
    with urlopen(req, timeout=15) as response:
        result = parse(response.read().decode("latin1"))
    if os.getenv("USE_PLACES") == "1":
        from .places import geocode

        geocode(result[0])
    return result


def refresh() -> list[Shelter]:
    return fetch()[0]
