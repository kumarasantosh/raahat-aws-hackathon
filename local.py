"""Single-machine preview. Keep bound to loopback."""

from hashlib import sha256
from secrets import compare_digest, token_urlsafe
from threading import Lock
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api import validate
from engine import read, snapshot

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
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


@app.post("/parse")
def parse():
    raise HTTPException(503, "AI unavailable")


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
        s.pop("result", None)
    return {"pending": True}


@app.get("/nights/{night}")
def get(night: str, authorization: str = Header("")):
    s = state(night, authorization)
    with s["lock"]:
        if "result" not in s:
            s["result"] = snapshot(s["seed"], s["minute"], s["events"])
        return s["result"]


if __name__ == "__main__":
    import uvicorn

    app.mount("/", StaticFiles(directory="web/out", html=True), name="app")
    uvicorn.run(app, host="127.0.0.1", port=8080)
