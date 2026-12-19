"""Generate browser types from the transport models."""

import json
import subprocess

from contracts.schema import BaseModel, BedState, Plan, Report, Shelter, Van


class Snapshot(BaseModel):
    shelters: list[Shelter]
    vans: list[Van]
    reports: list[Report]
    beds: list[BedState]
    plan: Plan
    minute: int
    temp: float
    approx: bool
    projected: dict[str, float]
    completed: int
    seed: int
    weather: dict[str, float | str] | None = None
    snapshot: dict[str, str] | None = None
    routing: str | None = None
    roads: dict[str,list[list[float]]] | None = None
    movement: dict[str,list[list[float]]] | None = None
    audit: dict[str, bool | list[str]] | None = None


schema = Snapshot.model_json_schema(mode="serialization")
for model in schema["$defs"].values():
    model["required"] = list(model["properties"])
subprocess.run(
    [
        "web/node_modules/.bin/json2ts",
        "--no-additionalProperties",
        "-o",
        "web/src/lib/contract.ts",
    ],
    input=json.dumps(schema),
    text=True,
    check=True,
)
