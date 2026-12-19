import hashlib
import hmac
import json
import os
import time

import boto3
from boto3.dynamodb.conditions import Key


def table():
    return boto3.resource("dynamodb").Table(os.environ["TABLE"])


def reply(status, data):
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json", "cache-control": "no-store"},
        "body": json.dumps(data),
    }


def key(night, sk="META"):
    return {"PK": "NIGHT#" + night, "SK": sk}


def credential(token):
    return hashlib.sha256(token.encode()).hexdigest()


def authenticate(night, token):
    if not isinstance(night, str) or not token or not isinstance(token, str):
        return
    item = table().get_item(Key=key(night), ConsistentRead=True).get("Item", {})
    if item.get("ttl", 0) > time.time() and hmac.compare_digest(
        item["digest"], credential(token)
    ):
        return item


def bearer(event):
    return (event.get("headers") or {}).get("authorization", "").removeprefix("Bearer ")


def query(group):
    params = {
        "IndexName": "Lookup",
        "KeyConditionExpression": Key("lookupKey").eq(group),
    }
    while True:
        page = table().query(**params)
        for row in page["Items"]:
            if row["ttl"] > time.time():
                yield row
        if "LastEvaluatedKey" not in page:
            break
        params["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def emit(kind, night):
    result = boto3.client("events").put_events(
        Entries=[
            {
                "Source": "raahat",
                "DetailType": kind,
                "Detail": json.dumps({"nightId": night}),
            }
        ]
    )
    if result["FailedEntryCount"]:
        raise RuntimeError("EventBridge failed")


def minute(meta):
    return min(
        360,
        int(meta["minute"])
        + max(0, int(time.time()) - int(meta["startedAt"])) * int(meta["speed"]) // 60,
    )
