import json
from datetime import datetime, timedelta

import boto3
import pytest
from fastapi.testclient import TestClient
from moto import mock_aws

from operations.gateway import app
from operations.service import IST, dispatch


def test_locked(monkeypatch):
    monkeypatch.delenv("OPERATOR_SECRET", raising=False)
    client = TestClient(app)
    assert client.get("/").status_code == 200
    assert client.post("/dispatch", json={"action": "read"}).status_code == 403
    assert client.get("/nights").status_code == 404


def test_shift(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
    monkeypatch.setenv("TABLE", "Shift")
    monkeypatch.setenv("USE_ROUTES", "0")
    with mock_aws():
        boto3.resource("dynamodb").create_table(
            TableName="Shift",
            BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "shiftId", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "shiftId", "AttributeType": "S"}],
        )
        now = datetime(2026, 12, 20, 23, 58, tzinfo=IST)

        def request(action, **params):
            resp = dispatch({"action": action, **params}, now)
            assert resp["statusCode"] == 200
            return json.loads(resp["body"])

        board = request("read")
        assert not any(board["state"].values()) and board["plan"] is None
        shift = board["shift"]
        with pytest.raises(ValueError):
            request("plan", revision=0, shift=shift, temperature=4)
        for kind, extra in [
            ("reports", {"fields": {"gender": "male"}}),
            ("vans", {"available": 2}),
            ("shelters", {"available": 1, "tag": "general"}),
        ]:
            board = request(
                "save",
                revision=board["revision"],
                shift=shift,
                entry={
                    "kind": kind,
                    "id": kind,
                    "lat": 28.61 + board["revision"] * 0.01,
                    "lng": 77.2,
                    **extra,
                },
            )
        assert (
            dispatch({"action": "remove", "revision": 0, "shift": shift}, now)[
                "statusCode"
            ]
            == 409
        )
        board = request("plan", revision=3, shift=shift, temperature=4)
        assert board["plan"]["assignments"] == {"reports": "shelters"}
        assert request("read")["plan"] == board["plan"]
        now += timedelta(minutes=31)
        assert request("read")["plan"] is None
        with pytest.raises(ValueError):
            request("plan", revision=4, shift=shift, temperature=4)
        now += timedelta(hours=4)
        assert not any(request("read")["state"].values())


def test_signed_gateway(monkeypatch):
    from types import SimpleNamespace

    from operations import gateway

    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
    monkeypatch.setenv("DISPATCH_URL", "https://example.invalid/dispatch")
    with mock_aws():
        secret = boto3.client("secretsmanager").create_secret(
            Name="dispatch", SecretString="test-key"
        )
        monkeypatch.setenv("OPERATOR_SECRET", secret["ARN"])

        def check_signature(self, req):
            assert req.url == "https://example.invalid/dispatch"
            assert (
                "/ap-south-1/execute-api/aws4_request" in req.headers["Authorization"]
            )
            assert json.loads(req.body) == {"action": "read"}
            return SimpleNamespace(content=b"{}", status_code=200)

        monkeypatch.setattr(gateway.URLLib3Session, "send", check_signature)
        client = TestClient(app)
        for token, status in [("wrong", 403), ("test-key", 200)]:
            assert (
                client.post(
                    "/dispatch",
                    json={"action": "read"},
                    headers={"Authorization": "Bearer " + token},
                ).status_code
                == status
            )
