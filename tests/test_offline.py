import json
from backend import api
from planner import handler


def test_sam_local_preview(monkeypatch):
    monkeypatch.setenv("AWS_SAM_LOCAL", "true")
    event = json.load(open("aws-tools/snapshot-event.json"))
    assert json.loads(api.handler(event, None)["body"])["locations"] > 0
    plan = handler.handler(json.load(open("aws-tools/plan-event.json")), None)
    assert plan["assignments"] > 0 and plan["firstRoute"]["stops"]
