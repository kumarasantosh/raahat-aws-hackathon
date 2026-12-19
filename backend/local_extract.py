"""Offline operator suggestions. No inference about priority or destination."""

import re

from contracts.schema import ReportFields

NUMBERS = (
    ("one", "ek", "एक"),
    ("two", "do", "दो"),
    ("three", "teen", "तीन"),
    ("four", "chaar", "char", "चार"),
    ("five", "paanch", "panch", "पांच", "पाँच"),
    ("six", "chhe", "che", "छह"),
    ("seven", "saat", "सात"),
    ("eight", "aath", "आठ"),
    ("nine", "nau", "नौ"),
    ("ten", "das", "दस"),
)
NUMBER = {word: n for n, words in enumerate(NUMBERS, 1) for word in words}
ELDER = (
    r"elderly|senior|old(?=\s+(?:man|woman|people|lady|person))|buzurg|bujurg|बुज़?ुर्ग|वृद्ध"
)
GIRL = r"girls?|bach(?:ch)?i(?:yan)?|बच्ची|बच्चियां|बच्चियाँ"
BOY = r"boys?|bachcha|ladka|लड़का"
CHILD = rf"{GIRL}|{BOY}|child(?:ren)?|kids?|bach(?:ch)?[ae]|बच्च[ेा]"
WOMAN = r"wom[ae]n|female|lady|ladies|mahila(?:yen|ein)?|aurat|महिला(?:एं|एँ)?|औरत"
MAN = r"m[ae]n|male|aadmi|admi|आदमी|पुरुष"
PEOPLE = rf"{CHILD}|{WOMAN}|{MAN}|adults?|people|persons?|log|लोग|individuals?"
COUNT = rf"(?P<n>{'|'.join(NUMBER)}|\d{{1,3}})\s+(?:(?:{ELDER})\s+)?(?:{PEOPLE})"
NO = r"nahin?|nhi|nai|नहीं|नही"
BLANKET = r"blankets?|kambal|कंबल|कम्बल"
MISSING = rf"(?:without|no|bina|बिना|has no|doesn't have|does not have)\s+(?:a\s+)?(?:{BLANKET})|(?:{BLANKET})\s+(?:{NO}|ke bina|के बिना|missing)"
WET = r"wet|soaked|drenched|bheeg[iae]|bhig[iae]|geel[iae]|gil[iae]|गील[ेाी]|भीग[ेाी]"
MEDICAL = rf"unresponsive|unconscious|not responding|no response|not responsive|behosh|बेहोश|(?:jawa+b|जवाब|response|hosh|होश)\s+(?:mein\s+|में\s+)?(?:{NO})"


def match(text, pattern):
    for m in re.finditer(rf"(?<!\w)(?:{pattern})(?!\w)", text, re.IGNORECASE):
        before = text[: m.start()]
        after = text[m.end() :]
        if re.search(r"(?:^|\s)(?:not|isn't|aren't|no)\s+$", before, re.IGNORECASE):
            continue
        if re.match(rf"\s+(?:{NO})(?!\w)", after, re.IGNORECASE):
            continue
        return m
    return None


def extract(text: str) -> dict:
    """Confidence is rule coverage, not a calibrated probability."""
    evidence = []

    def find(pattern):
        m = match(text, pattern)
        if m:
            evidence.append(m.group())
        return m

    fields = ReportFields()
    count = find(COUNT)
    if count:
        token = count["n"].lower()
        n = int(token) if token.isdecimal() else NUMBER[token]
        if 1 <= n <= 100:
            fields.count = n
    female = find(f"{GIRL}|{WOMAN}")
    male = find(f"{BOY}|{MAN}")
    if bool(female) != bool(male):
        fields.gender = "female" if female else "male"
    if find(CHILD):
        fields.ageGroup = "child"
    elif find(ELDER):
        fields.ageGroup = "elderly"
    elif female or male or find("adults?"):
        fields.ageGroup = "adult"
    fields.noBlanket = bool(find(MISSING))
    fields.wet = bool(find(WET))
    fields.unresponsive = bool(find(MEDICAL))
    hits = sum(
        (
            fields.gender != "unknown",
            fields.ageGroup != "unknown",
            bool(count),
            fields.noBlanket,
            fields.wet,
            fields.unresponsive,
        )
    )
    return {
        "fields": fields.model_dump(),
        "provider": "local-rules",
        "sourceQuotes": list(dict.fromkeys(evidence)),
        "confidence": round(hits / 6, 2),
    }
