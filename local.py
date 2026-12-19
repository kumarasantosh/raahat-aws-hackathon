"""Single-machine server: local preview, or one EC2 instance behind CloudFront.

Env: RAAHAT_HOST (default 127.0.0.1), PORT (8080), LIVE_WEATHER (1),
USE_ROUTES (0, Amazon Location matrix), NOVA_PROFILE + NOVA_REGION (Bedrock parse),
LOCATION_REGION, ALLOWED_ORIGIN.
"""

import os
import time
from backend.adapters import weather
from backend.streets import replay
from hashlib import sha256
from secrets import compare_digest, token_urlsafe
from threading import Lock
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api import validate
from engine import read
from planner.handler import run

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"]
    + [o for o in [os.getenv("ALLOWED_ORIGIN")] if o],
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
sessions = {}


@app.get("/snapshot")
def data():
    return read("snapshot")


@app.post("/nights")
def create(body: dict):
    token = token_urlsafe()
    night = uuid4().hex
    sessions[night] = {
        "key": sha256(token.encode()).digest(),
        "seed": int(body.get("seed", 7)),
        "minute": 0,
        "events": [],
        "lock": Lock(),
    }
    return {"nightId": night, "token": token}


def state(night, auth):
    s = sessions.get(night)
    if not s or not compare_digest(
        s["key"], sha256(auth.removeprefix("Bearer ").encode()).digest()
    ):
        raise HTTPException(403)
    return s


@app.get("/health")
def health():
    return {
        "ok": True,
        "bedrock": bool(os.getenv("NOVA_PROFILE")),
        "routes": os.getenv("USE_ROUTES") == "1",
    }


@app.post("/parse")
def parse(body: dict, authorization: str = Header("")):
    state(body.get("nightId", ""), authorization)
    text = body.get("text")
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 1000:
        raise HTTPException(400, "Invalid report")
    if not os.getenv("NOVA_PROFILE"):
        from backend.local_extract import extract

        return extract(text)
    try:
        from backend.parse_report import extract

        return extract(text)
    except Exception:  # noqa: BLE001 - manual entry must always remain possible
        raise HTTPException(503, "AI unavailable, fill fields by hand")


@app.post("/nights/{night}/{action}")
def update(night: str, action: str, body: dict, authorization: str = Header("")):
    s = state(night, authorization)
    with s["lock"]:
        if action == "start":
            s["minute"] = min(360, max(0, int(body.get("minute", 0))))
        elif action == "events":
            try:
                evt = validate(body)
            except (KeyError, TypeError, ValueError):
                raise HTTPException(422)
            s["events"].append({**evt, "minute": s["minute"]})
        else:
            raise HTTPException(404)
        if "result" in s:
            s["previous"] = s.pop("result")
    return {"pending": True}


@app.get("/nights/{night}")
def get(night: str, authorization: str = Header("")):
    s = state(night, authorization)
    with s["lock"]:
        if "result" not in s:
            if os.getenv("USE_ROUTES") == "1":
                s["result"] = run(s["seed"], s["minute"], s["events"])
            else:
                current = (
                    weather(int(time.time()) // 900)
                    if os.getenv("LIVE_WEATHER", "1") == "1"
                    else None
                )
                temp = current["apparent_temperature"] if current else 5
                s["result"] = replay(
                    s["seed"], s["minute"], s["events"], temp, s.pop("previous", None)
                )
                s["result"]["weather"] = current
        return s["result"]


if __name__ == "__main__":
    import uvicorn

    app.mount("/", StaticFiles(directory="web/out", html=True), name="app")
    uvicorn.run(
        app,
        host=os.getenv("RAAHAT_HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8080")),
    )
