"""External data for a plan. No IO in the solver itself."""

import json
import logging
import os
import time
from functools import lru_cache
from urllib.request import urlopen

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError


@lru_cache(maxsize=2)
def weather(slot):
    url = "https://api.open-meteo.com/v1/forecast?latitude=28.61&longitude=77.21&current=temperature_2m,apparent_temperature,wind_speed_10m&timezone=Asia%2FKolkata"
    try:
        with urlopen(url, timeout=2) as response:
            data = json.load(response)["current"]
        data["apparent_temperature"] = float(data["apparent_temperature"])
        return data
    except (ValueError, OSError, KeyError, TypeError):
        logging.getLogger(__name__).warning(
            "Weather unavailable, using demo temperature"
        )
        return None


def point(item):
    return (round(item.lng, 3), round(item.lat, 3))


@lru_cache(maxsize=4)
def matrix(points, slot):
    positions = [{"Position": list(x)} for x in points]
    polygon = [[[76.7, 28.3], [77.5, 28.3], [77.5, 29], [76.7, 29], [76.7, 28.3]]]
    client = boto3.client(
        "geo-routes",
        region_name=os.environ["LOCATION_REGION"],
        config=Config(connect_timeout=2, read_timeout=10, retries={"max_attempts": 0}),
    )
    result = client.calculate_route_matrix(
        Origins=positions,
        Destinations=positions,
        RoutingBoundary={"Geometry": {"Polygon": polygon}},
        TravelMode="Car",
    )
    return {
        (a, b): cell["Duration"] / 60
        for a, row in zip(points, result["RouteMatrix"])
        for b, cell in zip(points, row)
        if not cell.get("Error") and "Duration" in cell
    }


class Travel:
    def __init__(self, points):
        self.approx = False
        self.used_matrix = False
        try:
            self.times = matrix(
                tuple(sorted(set(points)))[:400], int(time.time()) // 600
            )
        except (BotoCoreError, ClientError, KeyError):
            self.times = {}
            logging.getLogger(__name__).warning(
                "Location unavailable, using approximate routing"
            )
            self.approx = True

    def __call__(self, a, b):
        from planner.weights import km

        key = (point(a), point(b))
        if key in self.times:
            self.used_matrix = True
            return self.times[key]
        self.approx = True
        return km(a, b) * 1.35 * 60 / 25
