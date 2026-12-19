"""Audit every minute of the default replay, including time-window boundaries."""

from contracts.schema import Plan, Van, Report, BedState, Shelter
from engine import snapshot
from planner import check

for minute in range(361):
    d = snapshot(7, minute, [])
    errors = check(
        Plan(**d["plan"]),
        *[
            list(map(cls.model_validate, d[k]))
            for k, cls in (
                ("vans", Van),
                ("reports", Report),
                ("beds", BedState),
                ("shelters", Shelter),
            )
        ],
    )
    assert not errors, (minute, errors)
print("Finished 361 checks")
