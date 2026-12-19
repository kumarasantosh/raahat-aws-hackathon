import json
import os
import time

import boto3

from .common import authenticate, query, table


def handler(event, context):
    ctx = event["requestContext"]
    key = {"PK": "CONN#" + ctx["connectionId"], "SK": "META"}
    if ctx["routeKey"] == "$connect":
        q = event.get("queryStringParameters") or {}
        meta = authenticate(q.get("nightId"), q.get("token"))
        if not meta:
            return {"statusCode": 403}
        table().put_item(
            Item={
                **key,
                "lookupKey": "WS#" + q["nightId"],
                "ttl": min(meta["ttl"], int(time.time()) + 7200),
            }
        )
    else:
        table().delete_item(Key=key)
    return {"statusCode": 200}


def push(event, context):
    night = event["detail"]["nightId"]
    client = boto3.client(
        "apigatewaymanagementapi", endpoint_url=os.environ["WS_ENDPOINT"]
    )
    for item in query("WS#" + night):
        try:
            client.post_to_connection(
                ConnectionId=item["PK"][5:],
                Data=json.dumps({"type": "refresh", "nightId": night}).encode(),
            )
        except client.exceptions.GoneException:
            table().delete_item(Key={"PK": item["PK"], "SK": "META"})
