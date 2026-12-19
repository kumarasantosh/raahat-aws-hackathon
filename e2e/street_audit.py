"""Inspect every seed 7 checkpoint with OSRM running and fixed scenario weather."""

from backend.streets import replay

previous = None
failures = []
for minute in range(361):
    d = replay(7, minute, [], 5, previous)
    if d["routing"] != "osrm" or not d["audit"]["ok"]:
        failures.append((minute, d["routing"], d["audit"]))
    if minute % 60 == 0:
        print(minute, len(failures), flush=True)
    previous = d
assert not failures, failures
print("361 OSRM plans audited")
