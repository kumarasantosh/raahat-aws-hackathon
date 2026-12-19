from typing import Literal

from pydantic import BaseModel, Field

CONTRACT_VERSION = "1"
ShelterTag = Literal[
    "general",
    "women",
    "family",
    "children",
    "handicapped",
    "deaddiction",
    "hospital_adjacent",
]


class Shelter(BaseModel):
    code: str
    name: str
    type: str
    tags: list[ShelterTag]
    capacity: int
    lat: float | None
    lng: float | None
    geocodeConfidence: float | None
    lastNightOccupancy: int | None
    reportedLastNight: bool


class BedState(BaseModel):
    code: str
    freeEstimate: int
    confidence: Literal["reported", "stale", "unknown"]
    lastUpdate: str
    source: str


class Van(BaseModel):
    vanId: str
    cluster: str
    agency: str
    capacity: int = 6
    lat: float
    lng: float
    status: Literal["idle", "enroute", "full", "offline"]
    onboard: list[str] = []


class ReportFields(BaseModel):
    ageGroup: Literal["child", "adult", "elderly", "unknown"] = "unknown"
    gender: Literal["male", "female", "unknown"] = "unknown"
    count: int = Field(default=1, ge=1, le=100)
    noBlanket: bool = False
    wet: bool = False
    unresponsive: bool = False
    notes: str | None = None


class Report(BaseModel):
    rid: str
    t: str
    lat: float
    lng: float
    text: str
    fields: ReportFields
    risk: float | None = None
    clusterId: str | None = None
    status: Literal["open", "assigned", "picked", "dropped", "not_found", "medical"] = (
        "open"
    )
    simulated: bool


class Stop(BaseModel):
    type: Literal["pickup", "drop", "depot"]
    ref: str
    eta: str
    people: int


class Route(BaseModel):
    vanId: str
    stops: list[Stop]


class Metrics(BaseModel):
    openReports: int
    highRiskOpen: int
    peopleSheltered: int
    medianMinutesToShelter: float | None
    unreachedBefore4am: int
    vanKm: float
    baseline: dict[str, float] | None = None  # same metrics for the baseline dispatcher


class Plan(BaseModel):
    planId: str
    nightId: str
    createdAt: str
    routes: list[Route]
    assignments: dict[str, str]  # rid -> shelter code (or "HOSPITAL")
    dropped: list[str]  # rids not servable before 04:00
    reasons: dict[str, str]  # rid -> deterministic explanation
    metrics: Metrics
    solveMs: int
    solverStatus: str
