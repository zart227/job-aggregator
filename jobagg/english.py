from __future__ import annotations

import re

FLUENT_PATTERNS = [
    re.compile(r"\bfluent english\b", re.I),
    re.compile(r"\bnative english\b", re.I),
    re.compile(r"\bc1\b", re.I),
    re.compile(r"\bc2\b", re.I),
    re.compile(r"\benglish native\b", re.I),
]

MODERATE_PATTERNS = [
    re.compile(r"\benglish (?:b1|b2|intermediate)\b", re.I),
    re.compile(r"\bworking knowledge of english\b", re.I),
    re.compile(r"\benglish required\b", re.I),
]


def detect_english_requirement(text: str) -> str | None:
    if not text:
        return None
    for p in FLUENT_PATTERNS:
        if p.search(text):
            return "fluent/native/C1+"
    for p in MODERATE_PATTERNS:
        if p.search(text):
            return "intermediate"
    if re.search(r"\benglish\b", text, re.I):
        return "mentioned"
    return None