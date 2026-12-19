import json
import os
import time

import boto3
from botocore.exceptions import ClientError

from .common import table


def handler(event, context):
    from ingest import fetch

    now = int(time.time())
    try:
        table().put_item(
            Item={"PK": "REFRESH", "SK": "META", "ttl": now + 43200},
            ConditionExpression="attribute_not_exists(PK) OR #t <= :now",
            ExpressionAttributeNames={"#t": "ttl"},
            ExpressionAttributeValues={":now": now + 30},
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return
        raise
    shelters, history, snapshot = fetch()
    key = f"snapshots/{now}.json"
    rows = [s.model_dump() for s in shelters]
    boto3.client("s3").put_object(
        Bucket=os.environ["BUCKET"],
        Key=key,
        Body=json.dumps(
            {"shelters": rows, "snapshot": snapshot, "history": history}
        ).encode(),
        ContentType="application/json",
    )
    with table().batch_writer() as db:
        for row in rows:
            db.put_item(
                Item={
                    "PK": "SHELTER#" + row["code"],
                    "SK": "META",
                    "data": json.dumps(row),
                    "history": json.dumps(history.get(row["code"], [])),
                }
            )
    table().put_item(
        Item={
            "PK": "DATA",
            "SK": "META",
            "snapshot": json.dumps(snapshot),
            "dataSnapshotKey": key,
        }
    )
