import pytest

from backend.local_extract import extract
from contracts.schema import ReportFields
from simulator import generate


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "Kashmere Gate ISBT ke bahar flyover ke neeche ek buzurg aadmi so rahe hain, kambal nahi hai, kaafi thand hai",
            {"ageGroup": "elderly", "gender": "male", "noBlanket": True},
        ),
        (
            "Gate 4: do bachchiyan bheegi hain, bina kambal",
            {
                "ageGroup": "child",
                "gender": "female",
                "count": 2,
                "wet": True,
                "noBlanket": True,
            },
        ),
        (
            "तीन बुज़ुर्ग महिलाएं हैं। कंबल नहीं है। कपड़े गीले हैं।",
            {
                "ageGroup": "elderly",
                "gender": "female",
                "count": 3,
                "noBlanket": True,
                "wet": True,
            },
        ),
        ("दो बच्चे बेहोश हैं।", {"ageGroup": "child", "count": 2, "unresponsive": True}),
        (
            "Three elderly women, no blankets, clothes soaked, not responding.",
            {
                "ageGroup": "elderly",
                "gender": "female",
                "count": 3,
                "noBlanket": True,
                "wet": True,
                "unresponsive": True,
            },
        ),
        (
            "Man is not wet and not unresponsive, has a blanket.",
            {"ageGroup": "adult", "gender": "male"},
        ),
        (
            "Aadmi geela nahi hai, behosh nahi hai. Kambal hai.",
            {"ageGroup": "adult", "gender": "male"},
        ),
        ("Gate 12 near 3 PM", {}),
        (
            "Two children are wet but responsive.",
            {"ageGroup": "child", "count": 2, "wet": True},
        ),
    ],
)
def test_fields(text, expected):
    result = extract(text)
    assert result["provider"] == "local-rules"
    assert result["fields"] == ReportFields(**expected).model_dump()
    assert all(q in text for q in result["sourceQuotes"])
    assert 0 <= result["confidence"] <= 1
    if not expected:
        assert result["confidence"] == 0


def test_seed_seven_templates():
    for r in generate(7):
        assert extract(r.text)["fields"] == r.fields.model_dump(), r.text
