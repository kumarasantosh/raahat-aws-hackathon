import gzip
import json
import os
import time
from heapq import nsmallest

import boto3
from botocore.exceptions import ClientError

from backend.adapters import Travel, point, weather
from backend.common import emit, key, minute, table
from contracts.schema import Report, Shelter, Van


def compute(meta, at):
    info = table().get_item(Key={"PK": "DATA", "SK": "META"}).get("Item")
    shelters = None
    if info:
        source = boto3.client("s3").get_object(
            Bucket=os.environ["BUCKET"], Key=info["dataSnapshotKey"]
        )
        shelters = [
            Shelter.model_validate(x) for x in json.load(source["Body"])["shelters"]
        ]
    result = run(
        int(meta["seed"]), at, [json.loads(e) for e in meta["events"]], shelters
    )
    if info:
        result["snapshot"] = json.loads(info["snapshot"])
    result["plan"]["nightId"] = meta["nightId"]
    return result


def run(seed, at, events, shelters=None):
    """Plan one minute with live weather and, if enabled, Amazon Location travel times."""
    from engine import snapshot
    from planner.weights import compatible, km

    now = weather(int(time.time()) // 900) if os.getenv("LIVE_WEATHER", "1") == "1" else None
    args = {
        "seed": seed,
        "minute": at,
        "events": events,
        "temp": now["apparent_temperature"] if now else 5,
        "shelters": shelters,
    }
    result = snapshot(**args)
    result["approx"] = True
    if os.getenv("USE_ROUTES") == "1":
        points = {point(Van(**v)) for v in result["vans"]}
        candidates = [
            Shelter(**s)
            for s in result["shelters"]
            if s["lat"] is not None and s["lng"] is not None
        ]
        for item in result["reports"]:
            r = Report(**item)
            if r.status not in ["open", "assigned", "picked"]:
                continue
            points.add(point(r))
            points.update(
                point(s)
                for s in nsmallest(
                    8,
                    (s for s in candidates if compatible(r, s)),
                    key=lambda s: km(r, s),
                )
            )
        travel = Travel(points)
        if travel.times:
            result = snapshot(**args, travel=travel)
            result["approx"] = travel.approx
    result["weather"] = now
    return result


def handler(event, context):
    if os.getenv("AWS_SAM_LOCAL") == "true" and event.get("localPreview") is True:
        from engine import snapshot
        state = snapshot(int(event["seed"]), int(event["minute"]), [])
        plan = state["plan"]
        return {"mode": "simulated", "seed": state["seed"], "minute": state["minute"],
                "vans": len(state["vans"]), "reports": len(state["reports"]),
                "assignments": len(plan["assignments"]), "solveMs": plan["solveMs"],
                "firstRoute": next((r for r in plan["routes"] if r["stops"]), None)}
    night = event["detail"]["nightId"]
    db = table()
    meta = db.get_item(Key=key(night), ConsistentRead=True).get("Item")
    if not meta or meta["ttl"] <= time.time():
        return
    at = minute(meta)
    seq = f"PLAN#{int(meta['revision']):06d}#{at:03d}"
    if seq == meta.get("latest"):
        return
    result = compute(meta, at)
    db.put_item(
        Item={
            **key(night, seq),
            "ttl": meta["ttl"],
            "payload": gzip.compress(json.dumps(result).encode()),
        }
    )
    try:
        db.update_item(
            Key=key(night),
            UpdateExpression="SET latest = :l"
            + (" REMOVE lookupKey" if at == 360 else ""),
            ConditionExpression="revision = :r AND (attribute_not_exists(latest) OR latest < :l)",
            ExpressionAttributeValues={":l": seq, ":r": meta["revision"]},
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return
        raise
    emit("Planned", night)
