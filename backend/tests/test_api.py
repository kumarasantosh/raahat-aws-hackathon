import json

import boto3
import pytest
from moto import mock_aws

from backend import api, parse_report, ws


@pytest.fixture
def runtime(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
    monkeypatch.setenv("TABLE", "Raahat")
    with mock_aws():
        boto3.resource("dynamodb").create_table(
            TableName="Raahat",
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": k, "AttributeType": "S"} for k in ["PK", "SK"]
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        yield


def request(path, body=None, token="", handler=api.handler):
    result = handler(
        {
            "rawPath": path,
            "requestContext": {
                "http": {"method": "POST" if body is not None else "GET"}
            },
            "body": json.dumps(body or {}),
            "headers": {"authorization": "Bearer " + token},
        },
        None,
    )
    return result["statusCode"], json.loads(result["body"])


def test_night(runtime):
    assert request("/nights", {"mode": "live"})[0] == 400
    code, data = request("/nights", {"seed": 7})
    assert code == 201
    path = "/nights/" + data["nightId"]
    assert request(path)[0] == 403
    token = data["token"]
    assert request(path, None, token)[0] == 202
    assert request(path + "/start", {"minute": 361}, token)[0] == 400
    assert request(path + "/start", {}, token)[0] == 202
    assert request(path + "/events", {"type": "anything"}, token)[0] == 400
    assert (
        request("/parse", {**data, "text": "ek buzurg"}, token, parse_report.handler)[0]
        == 503
    )
    ctx = {"routeKey": "$connect", "connectionId": "abc"}
    assert (
        ws.handler({"requestContext": ctx, "queryStringParameters": data}, None)[
            "statusCode"
        ]
        == 200
    )
    ctx["routeKey"] = "$disconnect"
    assert ws.handler({"requestContext": ctx}, None)["statusCode"] == 200


def test_plan_roundtrip(runtime, monkeypatch):
    from planner import handler as planner

    monkeypatch.setattr(planner, "weather", lambda slot: None)
    monkeypatch.setenv("USE_ROUTES", "0")
    _, data = request("/nights", {"seed": 7})
    path = "/nights/" + data["nightId"]
    token = data["token"]
    assert request(path + "/start", {"speed": 0, "minute": 15}, token)[0] == 202
    assert (
        request(path + "/events", {"type": "bed", "code": "demo", "free": 0}, token)[0]
        == 202
    )
    planner.handler({"detail": {"nightId": data["nightId"]}}, None)
    code, board = request(path, None, token)
    assert code == 200
    assert board["minute"] == 15
    assert board["approx"]
    assert board["plan"]["nightId"] == data["nightId"]
