"""Local-only OSRM routing for current decisions and street geometry for playback."""

import json, os
from urllib.request import urlopen
from functools import lru_cache
from math import hypot
from planner.weights import km
from engine import snapshot


def xy(item):
    return round(item.lng, 6), round(item.lat, 6)


def query(service, points, params):
    coords = ";".join(f"{x},{y}" for x, y in points)
    url = f"http://127.0.0.1:5001/{service}/v1/driving/{coords}?{params}"
    with urlopen(url, timeout=2) as response:
        data = json.load(response)
    if data["code"] != "Ok":
        raise ValueError(data["code"])
    return data


@lru_cache(2048)
def line(points):
    return query(
        "route",
        points,
        "overview=full&geometries=geojson&steps=false&continue_straight=false",
    )["routes"][0]["geometry"]["coordinates"]


@lru_cache(3)
def static_table(seed):
    from simulator import generate
    from engine import read

    points = list(
        dict.fromkeys(
            [(s["lng"], s["lat"]) for s in read("shelters") if s["lat"] is not None]
            + [xy(r) for r in generate(seed)]
        )
    )
    return {p: i for i, p in enumerate(points)}, query(
        "table", points, "annotations=duration&skip_waypoints=true"
    )["durations"]


@lru_cache(8)
def extra_rows(points, n):
    return query(
        "table",
        points,
        "annotations=duration&skip_waypoints=true&sources="
        + ";".join(map(str, range(n))),
    )["durations"]


class Roads:
    def __init__(self, seed=None):
        self.seed = seed
        self.static = {}
        self.approx = False
        self.index = {}
        self.paths = {}
        self.movement = {}

    def prepare(self, items):
        points = list(
            dict.fromkeys(
                xy(i) for i in items if i.lat is not None and i.lng is not None
            )
        )
        if len(points) > 600:
            raise ValueError("Local matrix size exceeded")
        if self.seed is not None:
            self.static, self.base = static_table(self.seed)
            additional = [p for p in points if p not in self.static]
            # Moving vans can be origins. Manually pinned pickups also need columns.
            if all(xy(item) in self.static or hasattr(item, "vanId") for item in items):
                points = additional + list(self.static)
                self.index = {p: i for i, p in enumerate(points)}
                self.table = (
                    extra_rows(tuple(points), len(additional)) if additional else []
                )
                return
            self.static = {}
        self.index = {p: i for i, p in enumerate(points)}
        self.table = query("table", points, "annotations=duration&skip_waypoints=true")[
            "durations"
        ]

    def __call__(self, a, b):
        x, y = xy(a), xy(b)
        if x in self.static and y in self.static:
            duration = self.base[self.static[x]][self.static[y]]
        elif self.index[x] < len(self.table):
            duration = self.table[self.index[x]][self.index[y]]
        else:
            # Routing's unused return arcs to a van start.
            return km(a, b) * 1.35 * 60 / 25
        if duration is None:
            self.approx = True
            return km(a, b) * 1.35 * 60 / 25
        return duration / 60

    def position(self, van, target, fraction):
        path = line((xy(van), xy(target)))
        spans = [
            hypot((a[0] - b[0]) * 0.88, a[1] - b[1]) for a, b in zip(path, path[1:])
        ]
        left = sum(spans) * fraction
        for a, b, length in zip(path, path[1:], spans):
            if length and left <= length:
                return tuple(x + (y - x) * left / length for x, y in zip(a, b))
            left -= length
        return path[-1]

    def geometry(self, d, previous):
        locations = {r["rid"]: (r["lng"], r["lat"]) for r in d["reports"]}
        sites = {s["code"]: (s["lng"], s["lat"]) for s in d["shelters"]}
        plan = d["plan"]
        starts = {v["vanId"]: (v["lng"], v["lat"]) for v in d["vans"]}
        if previous and previous["minute"] + 1 == d["minute"]:
            for v in previous["vans"]:
                key = v["vanId"]
                start = (v["lng"], v["lat"])
                if start != starts[key]:
                    self.movement[key] = line((start, starts[key]))
        for route in plan["routes"]:
            key = route["vanId"]
            points = [starts[key]]
            for s in route["stops"]:
                points.append(
                    locations[s["ref"]]
                    if s["type"] == "pickup"
                    else sites[plan["assignments"][s["ref"]]]
                )
            if len(points) > 1:
                self.paths[key] = line(tuple(points))


def replay(seed, minute, events, temp, previous=None):
    router = Roads(seed)
    if os.getenv("LOCAL_ROADS", "1") == "1":
        try:
            result = snapshot(seed, minute, events, travel=router, temp=temp)
            result["approx"] = router.approx
            router.geometry(result, previous)
            return dict(
                result,
                roads=router.paths,
                movement=router.movement,
                routing="mixed" if router.approx else "osrm",
            )
        except (OSError, ValueError, IndexError, KeyError, TypeError) as exc:
            import logging

            logging.getLogger(__name__).warning(
                "Road routing unavailable (%s)", type(exc).__name__
            )
    return dict(
        snapshot(seed, minute, events, temp=temp),
        roads={},
        movement={},
        routing="approx",
    )
