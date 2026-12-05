from __future__ import annotations

import re

SENIOR_PATTERNS = [
    re.compile(r"\bsenior\b", re.I),
    re.compile(r"\bsr\.\b", re.I),
    re.compile(r"\bsr\s+(?:engineer|developer|software)", re.I),
    re.compile(r"\bstaff\b", re.I),
    re.compile(r"\bprincipal\b", re.I),
    re.compile(r"\blead\b", re.I),
    re.compile(r"\bтимлид\b", re.I),
    re.compile(r"\bведущ", re.I),
    re.compile(r"\bстарш", re.I),
    re.compile(r"\bhead of\b", re.I),
    re.compile(r"\bdirector\b", re.I),
    re.compile(r"\bvice president\b", re.I),
    re.compile(r"\bvp\b", re.I),
    re.compile(r"\barchitect\b", re.I),
    re.compile(r"\bse\s*(?:iii|3|iv|4)\b", re.I),
]

# Engineer 2 / P2 / II are mid-level, not senior.
NOT_SENIOR_OVERRIDE = [
    re.compile(r"\bengineer\s*(?:ii|2|iii|3)\b", re.I),
    re.compile(r"\bsoftware engineer ii\b", re.I),
    re.compile(r"\bsupport engineer 2\b", re.I),
    re.compile(r"\bp2\b", re.I),
    re.compile(r"\bse\s*ii\b", re.I),
]

MIDDLE_PATTERNS = [
    re.compile(r"\bmiddle\b", re.I),
    re.compile(r"\bmid[- ]?level\b", re.I),
    re.compile(r"\bintermediate\b", re.I),
    re.compile(r"\bregular\b", re.I),
    re.compile(r"\bse\s*ii\b", re.I),
    re.compile(r"\bsoftware engineer ii\b", re.I),
    re.compile(r"\b2-4 years\b", re.I),
    re.compile(r"\b2\+ years\b", re.I),
    re.compile(r"\b3\+ years\b", re.I),
]

JUNIOR_PLUS_PATTERNS = [
    re.compile(r"\bjunior\s*\+", re.I),
    re.compile(r"\bearly career\b", re.I),
]

JUNIOR_PATTERNS = [
    re.compile(r"\bjunior\b", re.I),
    re.compile(r"\bentry[- ]?level\b", re.I),
    re.compile(r"\bgraduate\b", re.I),
    re.compile(r"\bintern\b", re.I),
    re.compile(r"\bse\s*i\b", re.I),
]

YEARS_PATTERN = re.compile(
    r"(?P<n>\d{1,2})\s*\+\s*years?|(?P<range>\d{1,2})\s*[-–]\s*(?P<range2>\d{1,2})\s*years?",
    re.I,
)


def _as_text(value: str | list | None) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return " ".join(str(v) for v in value)
    return str(value)


def detect_seniority(title: str = "", seniority_field: str | list | None = "", text: str = "") -> tuple[str | None, str | None]:
    blob = " ".join(filter(None, [_as_text(title), _as_text(seniority_field), _as_text(text)]))
    if not blob.strip():
        return None, None

    years = None
    m = YEARS_PATTERN.search(blob)
    if m:
        if m.group("n"):
            years = f"{m.group('n')}+ years"
        elif m.group("range"):
            years = f"{m.group('range')}-{m.group('range2')} years"

    field_l = _as_text(seniority_field).lower().strip()
    if field_l in ("senior", "lead", "staff", "principal"):
        return "senior", years
    if field_l in ("mid", "middle", "mid-level", "intermediate", "regular"):
        return "middle", years
    if field_l in ("junior", "entry", "entry-level"):
        return "junior", years

    for p in NOT_SENIOR_OVERRIDE:
        if p.search(blob):
            for mp in MIDDLE_PATTERNS:
                if mp.search(blob):
                    return "middle", years
            if re.search(r"\bii\b|\b2\b", blob, re.I):
                return "middle", years

    for p in SENIOR_PATTERNS:
        if p.search(blob):
            return "senior", years
    for p in MIDDLE_PATTERNS:
        if p.search(blob):
            return "middle", years
    for p in JUNIOR_PLUS_PATTERNS:
        if p.search(blob):
            return "junior+", years
    for p in JUNIOR_PATTERNS:
        if p.search(blob) and not re.search(r"junior\+", blob, re.I):
            return "junior", years

    if years and re.search(r"[5-9]\d*\+?\s*years?", blob, re.I):
        return "senior", years

    return None, years