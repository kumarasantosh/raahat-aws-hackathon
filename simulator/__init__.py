"""Synthetic scenario only. The clock is fixed so seeds replay across hosts."""

import random
from datetime import datetime, timedelta

from contracts.schema import Report, ReportFields

START = datetime.fromisoformat("2026-12-19T22:00:00+05:30")
HOTSPOTS = [
    ("Kashmere Gate ISBT", 28.6675, 77.2286),
    ("Old Delhi Railway Station", 28.6609, 77.227),
    ("New Delhi Station", 28.6427, 77.2195),
    ("Nizamuddin Station", 28.5889, 77.2543),
    ("Sarai Kale Khan ISBT", 28.589, 77.258),
    ("Anand Vihar ISBT", 28.6465, 77.3153),
    ("AIIMS Gate 4", 28.569, 77.208),
    ("Jama Masjid", 28.6507, 77.2334),
    ("Mori Gate", 28.665, 77.2209),
    ("Raja Garden flyover", 28.6547, 77.1248),
    ("Azadpur flyover", 28.7074, 77.1808),
    ("GTB Hospital", 28.6849, 77.3091),
    ("Bangla Sahib", 28.6264, 77.209),
    ("Nehru Place Metro", 28.5513, 77.2519),
    ("Lahori Gate", 28.6578, 77.218),
    ("Dwarka Sector 10", 28.581, 77.057),
    ("Rohini West Metro", 28.7146, 77.1155),
    ("Janakpuri West Metro", 28.629, 77.078),
]


def generate(seed: int) -> list[Report]:
    rng = random.Random(seed)
    reports = []
    elapsed = 0.0
    while True:
        elapsed += rng.expovariate(150 / (360 * 60))
        if elapsed >= 360 * 60:
            return reports
        name, lat, lng = rng.choice(HOTSPOTS)
        age = rng.choices(["adult", "elderly", "child"], [72, 21, 7])[0]
        gender = "female" if rng.random() < 0.2 else "male"
        count = rng.choices([1, 2, 3, 4], [86, 9, 4, 1])[0]
        fields = ReportFields(
            ageGroup=age,
            gender=gender,
            count=count,
            noBlanket=rng.random() < 0.4,
            wet=rng.random() < 0.12,
            unresponsive=rng.random() < 0.025,
        )
        who = ("buzurg " if age == "elderly" else "") + (
            ("bachchi" if gender == "female" else "bachcha")
            if age == "child"
            else ("mahila" if gender == "female" else "aadmi")
        )
        subject = f"ek {who}" if count == 1 else f"{count} log, ek {who} bhi"
        text = f"{name} ke paas {subject}. " + rng.choice(
            ["Thand mein baithe hain.", "Khule mein hain.", "Footpath par hain."]
        )
        if fields.noBlanket:
            text += " Kambal nahi hai."
        if fields.wet:
            text += " Kapde geele hain."
        if fields.unresponsive:
            text += " Awaaz dene par jawaab nahi de rahe."
        reports.append(
            Report(
                rid=f"R{len(reports) + 1:03}",
                t=(START + timedelta(seconds=int(elapsed))).isoformat(),
                lat=round(lat + rng.gauss(0, 0.002), 6),
                lng=round(lng + rng.gauss(0, 0.002), 6),
                text=text,
                fields=fields,
                simulated=True,
            )
        )
