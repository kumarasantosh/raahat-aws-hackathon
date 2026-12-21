"""Run real SDK serializers and Strands with offline AWS service responses."""

import json

import boto3
import pytest
from botocore.stub import ANY, Stubber

from backend import adapters, parse_report


@pytest.fixture
def aws(monkeypatch):
    monkeypatch.setenv("LOCATION_REGION", "ap-south-1")
    monkeypatch.setenv("NOVA_REGION", "ap-south-1")
    monkeypatch.setenv("NOVA_PROFILE", "apac.amazon.nova-lite-v1:0")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "offline")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "offline")
    session = boto3.Session(region_name="ap-south-1")
    clients = {name: session.client(name) for name in ("geo-routes", "bedrock-runtime")}
    monkeypatch.setattr(
        boto3.session.Session,
        "client",
        lambda self, service_name, **kw: clients[service_name],
    )
    adapters.matrix.cache_clear()
    yield clients
    adapters.matrix.cache_clear()


def test_location_matrix(aws):
    points = ((77.2, 28.6), (77.3, 28.65))

    def cell(n):
        return {"Duration": n, "Distance": n * 5}

    with Stubber(aws["geo-routes"]) as stub:
        positions = [{"Position": list(p)} for p in points]
        stub.add_response(
            "calculate_route_matrix",
            {
                "RouteMatrix": [[cell(0), cell(420)], [cell(540), cell(0)]],
                "PricingBucket": "test",
                "ErrorCount": 0,
                "RoutingBoundary": {"Unbounded": True},
            },
            {
                "Origins": positions,
                "Destinations": positions,
                "RoutingBoundary": ANY,
                "TravelMode": "Car",
            },
        )
        travel = adapters.Travel(points)
        assert travel.times[points] == 7 and travel.times[points[::-1]] == 9
        adapters.Travel(points)
        stub.assert_no_pending_responses()


def test_nova_hinglish(aws):
    pytest.importorskip("strands")
    fields = {"gender": "male", "ageGroup": "elderly", "noBlanket": True}
    response = {
        "fields": fields,
        "confidence": 0.92,
        "sourceQuotes": ["buzurg aadmi", "kambal nahi hai"],
    }
    with Stubber(aws["bedrock-runtime"]) as stub:
        stub.add_response(
            "converse",
            {
                "output": {
                    "message": {
                        "role": "assistant",
                        "content": [{"text": json.dumps(response)}],
                    }
                },
                "stopReason": "end_turn",
                "usage": {"inputTokens": 12, "outputTokens": 20, "totalTokens": 32},
                "metrics": {"latencyMs": 10},
            },
        )
        parsed = parse_report.extract("Kashmere Gate par buzurg aadmi, kambal nahi hai")
        assert parsed["provider"] == "bedrock" and parsed["fields"]["noBlanket"]
        assert "risk" not in parsed["fields"]
        stub.assert_no_pending_responses()
