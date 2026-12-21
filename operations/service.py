"""One operator-managed Delhi shift. No generated incidents or inferred rescues."""

import json
import os
from datetime import datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from botocore.exceptions import ClientError
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from backend.adapters import Travel, point
from backend.common import reply, table
from contracts.schema import BedState, Report, ReportFields, Shelter, ShelterTag, Van
from planner import check, plan

IST = ZoneInfo("Asia/Kolkata")


class Entry(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    kind: Literal["reports", "shelters", "vans"]
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,32}$")
    lat: float = Field(ge=28, le=29.2)
    lng: float = Field(ge=76.5, le=77.8)
    fields: ReportFields | None = None
    tag: ShelterTag | None = None
    available: int | None = Field(default=None, ge=0, le=10000)


def optimize(state, now, temp):
    if 4 <= now.hour < 22:
        raise ValueError("Planning is available from 22:00 to 04:00 IST.")
    vans = []
    shelters = []
    beds = []
    reports = []
    for group, rows in state.items():
        for key, row in rows.items():
            loc = {"lat": row["lat"], "lng": row["lng"]}
            if group == "reports":
                reports.append(
                    Report(
                        rid=key,
                        t=row["updated"],
                        text="",
                        fields=row["fields"],
                        simulated=False,
                        **loc,
                    )
                )
                continue
            if now - datetime.fromisoformat(row["updated"]) >= timedelta(minutes=30):
                continue
            if not row["available"]:
                continue
            if group == "vans":
                vans.append(
                    Van(
                        vanId=key,
                        capacity=row["available"],
                        agency="",
                        cluster="",
                        status="idle",
                        **loc,
                    )
                )
            else:
                shelters.append(
                    Shelter(
                        code=key,
                        name=key,
                        type=row["tag"],
                        tags=[row["tag"]],
                        capacity=row["available"],
                        geocodeConfidence=None,
                        lastNightOccupancy=None,
                        reportedLastNight=False,
                        **loc,
                    )
                )
                beds.append(
                    BedState(
                        code=key,
                        freeEstimate=row["available"],
                        confidence="reported",
                        lastUpdate=row["updated"],
                        source="caretaker",
                    )
                )
    if not all([vans, shelters, reports]):
        raise ValueError(
            "Enter a report and confirm van seats and shelter beds within the last 30 minutes."
        )
    travel = None
    if os.getenv("USE_ROUTES") == "1":
        travel = Travel({point(item) for item in vans + shelters + reports})
    result = plan(now, vans, reports, beds, shelters, travel, temp)
    if check(result, vans, reports, beds, shelters):
        raise ValueError("Plan failed validation. Review dispatch manually.")
    source = "Distance estimates"
    if travel and travel.used_matrix:
        source = "Amazon Location + estimates" if travel.approx else "Amazon Location"
    expires = min(
        [
            now + timedelta(minutes=5),
            now.replace(hour=4, minute=0, second=0, microsecond=0)
            + timedelta(days=int(now.hour >= 22)),
        ]
        + [
            datetime.fromisoformat(row["updated"]) + timedelta(minutes=30)
            for group in ("shelters", "vans")
            for row in state[group].values()
            if now - datetime.fromisoformat(row["updated"]) < timedelta(minutes=30)
            and row["available"]
        ]
    )
    return {
        **result.model_dump(),
        "routing": source,
        "temperature": temp,
        "expiresAt": expires.isoformat(),
    }


def dispatch(body, now):
    action = body["action"]
    if action == "parse":
        text = body["text"]
        if (
            not isinstance(text, str)
            or not 1 <= len(text.strip()) <= 1000
            or not os.getenv("NOVA_PROFILE")
        ):
            raise ValueError(
                "Bedrock unavailable or invalid text. Enter details manually."
            )
        from backend.parse_report import extract

        try:
            return reply(200, extract(text))
        except Exception:  # noqa: BLE001 - fail closed on provider errors
            return reply(
                503, {"error": "Extraction unavailable. Enter details manually."}
            )
    shift = (now - timedelta(hours=4)).date().isoformat()
    db = table()
    key = {"shiftId": shift}
    row = db.get_item(Key=key, ConsistentRead=True).get("Item", {})
    state = json.loads(row.get("payload", '{"reports":{},"vans":{},"shelters":{}}'))
    revision = int(row.get("revision", 0))
    result = json.loads(row.get("proposal", "null"))
    if result and now >= datetime.fromisoformat(result["expiresAt"]):
        result = None
    if action != "read":
        if body.get("revision") != revision or body.get("shift") != shift:
            return reply(409, {"error": "Shift changed. Refresh before editing."})
        result = None
        if action == "save":
            item = Entry.model_validate(body["entry"])
            if item.kind == "reports":
                if item.fields is None or item.id in state["reports"]:
                    raise ValueError("Use a new report ID.")
                item.fields.notes = None
            elif (
                item.available is None
                or (item.kind == "shelters" and not item.tag)
                or (item.kind == "vans" and item.available > 60)
            ):
                raise ValueError("Check availability and shelter type.")
            if item.kind != "reports":
                item.fields = None
            state[item.kind][item.id] = {
                **item.model_dump(),
                "updated": now.isoformat(),
            }
        elif action == "remove":
            del state[body["kind"]][body["id"]]
        elif action == "plan":
            temp = body["temperature"]
            if type(temp) not in (int, float) or not -20 <= temp <= 55:
                raise ValueError("Enter current temperature.")
            result = optimize(state, now, temp)
        else:
            raise KeyError
        payload = json.dumps(state)
        proposal = json.dumps(result)
        if len(payload) + len(proposal) > 350000 or sum(map(len, state.values())) > 200:
            return reply(413, {"error": "Shift limit reached. Review active records."})
        db.put_item(
            Item={
                **key,
                "payload": payload,
                "proposal": proposal,
                "revision": revision + 1,
                "expires": int(now.timestamp()) + 86400,
            },
            ConditionExpression="attribute_not_exists(shiftId) OR revision = :old",
            ExpressionAttributeValues={":old": revision},
        )
        revision += 1
    return reply(
        200,
        {
            "shift": shift,
            "state": state,
            "revision": revision,
            "plan": result,
            "bedrock": bool(os.getenv("NOVA_PROFILE")),
            "time": now.isoformat(),
        },
    )


def handler(event, context):
    try:
        return dispatch(json.loads(event["body"]), datetime.now(IST))
    except (KeyError, TypeError, ValidationError, json.JSONDecodeError):
        return reply(400, {"error": "Check record details."})
    except ValueError as exc:
        return reply(422, {"error": str(exc)})
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return reply(409, {"error": "Concurrent update. Refresh first."})
        raise
