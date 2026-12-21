"""EC2 serves static assets and signs authenticated requests to the private workflow."""

import hmac
import os
from pathlib import Path

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.httpsession import URLLib3Session
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool

app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
ROOT = Path(__file__).parent


@app.middleware("http")
async def secure(request, call_next):
    response = await call_next(request)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        }
    )
    return response


@app.get("/")
def index():
    return FileResponse(ROOT / "index.html")


@app.get("/app.js")
def js():
    return FileResponse(ROOT / "app.js")


@app.get("/style.css")
def css():
    return FileResponse(ROOT / "style.css")


def forward(token, data):
    session = boto3.Session()
    secret = session.client("secretsmanager").get_secret_value(
        SecretId=os.environ["OPERATOR_SECRET"]
    )["SecretString"]
    if not hmac.compare_digest(token.encode(), ("Bearer " + secret).encode()):
        raise HTTPException(403, "Access denied")
    req = AWSRequest(
        method="POST",
        url=os.environ["DISPATCH_URL"],
        data=data,
        headers={"Content-Type": "application/json"},
    )
    SigV4Auth(
        session.get_credentials().get_frozen_credentials(),
        "execute-api",
        session.region_name,
    ).add_auth(req)
    res = URLLib3Session(timeout=32).send(req.prepare())
    return Response(
        res.content, status_code=res.status_code, media_type="application/json"
    )


@app.post("/dispatch")
async def dispatch(request: Request):
    token = request.headers.get("authorization", "")
    if (
        not token.startswith("Bearer ")
        or not os.getenv("OPERATOR_SECRET")
        or not os.getenv("DISPATCH_URL")
    ):
        raise HTTPException(403, "Operator access required")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > 16384:
            raise HTTPException(413, "Request too large")
        data.extend(chunk)
    return await run_in_threadpool(forward, token, bytes(data))
