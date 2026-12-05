from __future__ import annotations

import re

HOURS_RE = re.compile(
    r"(?P<n>\d{1,2})\s*(?:-|to|–)\s*(?P<n2>\d{1,2})?\s*(?:hours?|hrs?)\s*(?:/|per\s*)?week",
    re.I,
)
SINGLE_HOURS_RE = re.compile(r"(?P<n>\d{1,2})\s*(?:hours?|hrs?)\s*(?:/|per\s*)?week", re.I)


def detect_hours(text: str) -> str | None:
    if not text:
        return None
    m = HOURS_RE.search(text)
    if m:
        if m.group("n2"):
            return f"{m.group('n')}-{m.group('n2')} h/week"
        return f"{m.group('n')} h/week"
    m = SINGLE_HOURS_RE.search(text)
    if m:
        return f"{m.group('n')} h/week"
    if re.search(r"\bpart[- ]?time\b", text, re.I):
        return "part-time"
    if re.search(r"\bfull[- ]?time\b", text, re.I):
        return "full-time"
    return None