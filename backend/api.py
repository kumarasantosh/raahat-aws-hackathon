import gzip
import json
import re
import os
import secrets
import time
import uuid
from pathlib import Path

from botocore.exceptions import ClientError

from contracts.schema import ReportFields

from .common import (
    authenticate,
    bearer,
    credential,
    emit,
    key,
    minute,
    query,
    reply,
    table,
)


def integer(value, low, high):
    if type(value) != int or not low <= value <= high:
        raise ValueError
    return value


def identifier(value):
    if not isinstance(value, str) or not 0 < len(value) <= 80:
        raise ValueError
    return value


def validate(body):
    kind = body["type"]
    if kind == "report":
        lat, lng = float(body["lat"]), float(body["lng"])
        if not (
            28 <= lat <= 29.2
            and 76.5 <= lng <= 77.8
            and isinstance(body["text"], str)
            and len(body["text"]) <= 1000
        ):
            raise ValueError
        return {
            "type": kind,
            "text": body["text"],
            "lat": lat,
            "lng": lng,
            "fields": ReportFields.model_validate(body["fields"]).model_dump(),
        }
    if kind == "bed":
        return {
            "type": kind,
            "code": identifier(body["code"]),
            "free": integer(body["free"], 0, 10000),
        }
    if kind == "split":
        return {"type": kind, "rid": identifier(body["rid"])}
    if kind in ["picked", "dropped", "not_found"]:
        return {
            "type": kind,
            "rid": identifier(body["rid"]),
            "vanId": identifier(body["vanId"]),
            **({"code": identifier(body["code"])} if kind == "dropped" else {}),
        }
    raise ValueError


def handler(event, context):
    if event.get("source") == "aws.events":
        for row in query("ACTIVE"):
            emit("Changed", row["nightId"])
        return
    try:
        return request(event)
    except (ValueError, TypeError, KeyError, OverflowError):
        return reply(400, {"error": "Invalid request"})
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return reply(409, {"error": "Concurrent update, retry"})
        raise


def request(event):
    raw = event.get("body") or "{}"
    if len(raw) > 4096:
        raise ValueError
    body = json.loads(raw)
    if not isinstance(body, dict):
        raise TypeError
    path = event["rawPath"]
    method = event["requestContext"]["http"]["method"]
    now = int(time.time())
    if path == "/snapshot" and method == "GET":
        # SAM's offline demonstration uses the published, bundled snapshot.
        if os.getenv("AWS_SAM_LOCAL") == "true":
            return reply(200, json.loads(Path("data/snapshot.json").read_text()))
        data = table().get_item(Key={"PK": "DATA", "SK": "META"}).get("Item")
        return reply(
            200,
            json.loads(
                data["snapshot"] if data else Path("data/snapshot.json").read_text()
            ),
        )
    if path == "/nights" and method == "POST":
        if body.get("mode", "simulated") != "simulated":
            raise ValueError
        night = uuid.uuid4().hex
        token = secrets.token_urlsafe(32)
        table().put_item(
            Item={
                **key(night),
                "nightId": night,
                "mode": "simulated",
                "digest": credential(token),
                "ttl": now + 28800,
                "seed": integer(body.get("seed", 7), 0, 2**31 - 1),
                "speed": 0,
                "minute": 0,
                "startedAt": now,
                "revision": 0,
                "events": [],
            }
        )
        return reply(201, {"nightId": night, "token": token})
    match = re.fullmatch("/nights/([a-f0-9]{32})(?:/(events|start))?", path)
    if not match:
        return reply(404, {"error": "Unknown endpoint"})
    night, action = match.groups()
    meta = authenticate(night, bearer(event))
    if not meta:
        return reply(403, {"error": "Session unavailable"})
    if method == "GET" and not action:
        if not meta.get("latest", "").startswith(f"PLAN#{int(meta['revision']):06d}#"):
            return reply(202, {"pending": True})
        row = table().get_item(Key=key(night, meta["latest"]), ConsistentRead=True)[
            "Item"
        ]
        return reply(200, json.loads(gzip.decompress(bytes(row["payload"]))))
    if method != "POST" or not action:
        return reply(405, {"error": "Method unavailable"})
    revision = meta["revision"]
    meta["revision"] += 1
    if action == "start":
        speed = integer(body.get("speed", 60), 0, 60)
        if speed not in [0, 1, 30, 60]:
            raise ValueError
        meta.update(
            startedAt=now,
            speed=speed,
            minute=integer(body.get("minute", minute(meta)), 0, 360),
        )
        if speed:
            meta["lookupKey"] = "ACTIVE"
        else:
            meta.pop("lookupKey", None)
    else:
        if len(meta["events"]) >= 100:
            return reply(409, {"error": "Start a new demo night"})
        entry = json.dumps(
            {**validate(body), "minute": minute(meta)}, ensure_ascii=False
        )
        if len(entry.encode()) > 3000:
            raise ValueError
        meta["events"].append(entry)
    table().put_item(
        Item=meta,
        ConditionExpression="revision = :r",
        ExpressionAttributeValues={":r": revision},
    )
    emit("Changed", night)
    return reply(202, {"pending": True})
