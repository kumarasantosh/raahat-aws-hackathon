from types import SimpleNamespace
from backend import streets
from engine import snapshot


def test_matrix(monkeypatch):
    a, b = SimpleNamespace(lat=28.6, lng=77.2), SimpleNamespace(lat=28.7, lng=77.1)
    monkeypatch.setattr(
        streets, "query", lambda *args: {"durations": [[0, 180], [None, 0]]}
    )
    router = streets.Roads()
    router.prepare([a, b])
    assert router(a, b) == 3 and not router.approx
    assert router(b, a) > 0 and router.approx


def test_offline(monkeypatch):
    def down(*args):
        raise OSError

    monkeypatch.setattr(streets, "query", down)
    d = streets.replay(7, 25, [], 5)
    assert d["approx"] and not d["roads"] and d["audit"]["ok"]


def test_audit_failure(monkeypatch):
    import planner

    monkeypatch.setattr(planner, "check", lambda *args: ["Unexpected stop"])
    assert snapshot(7, 0, [])["audit"] == {"ok": False, "errors": ["Unexpected stop"]}


def test_preview_weather_fallback_and_manual_report(monkeypatch):
    import local
    from fastapi.testclient import TestClient

    monkeypatch.setenv("LOCAL_ROADS", "0")
    monkeypatch.setenv("USE_ROUTES", "0")
    monkeypatch.setenv("LIVE_WEATHER", "1")
    monkeypatch.setenv("NOVA_PROFILE", "")
    monkeypatch.setattr(local, "weather", lambda _: None)
    client = TestClient(local.app)
    s = client.post("/nights", json={"seed": 7}).json()
    client.headers.update({"Authorization": "Bearer " + s["token"]})
    path = "/nights/" + s["nightId"]
    d = client.get(path).json()
    assert d["weather"] is None and d["temp"] == 5 and d["routing"] == "approx"
    monkeypatch.setattr(local, "weather", lambda _: dict(apparent_temperature=7.4))
    client.post(path + "/start", json={"minute": 10})
    assert client.get(path).json()["temp"] == 7.4
    r = client.post(
        "/parse",
        json={"nightId": s["nightId"], "text": "ek buzurg aadmi, kambal nahi hai"},
    ).json()
    assert r["provider"] == "local-rules" and r["fields"]["noBlanket"]
    assert all(
        not report["rid"].startswith("M")
        for report in client.get(path).json()["reports"]
    )
