from __future__ import annotations

import re

EMPLOYMENT_MAP = [
    (re.compile(r"\bpart[- ]?time\b", re.I), "part_time"),
    (re.compile(r"\bfreelance\b", re.I), "freelance"),
    (re.compile(r"\bcontract(?:or)?\b", re.I), "contract"),
    (re.compile(r"\bb2b\b", re.I), "b2b"),
    (re.compile(r"\bhourly\b", re.I), "hourly"),
    (re.compile(r"\bproject[- ]?based\b", re.I), "project"),
    (re.compile(r"\bfull[- ]?time\b", re.I), "full_time"),
    (re.compile(r"\btemporary\b", re.I), "temporary"),
]


def detect_employment_type(text: str, job_type_field: str = "") -> str | None:
    combined = f"{job_type_field} {text}"
    for pattern, label in EMPLOYMENT_MAP:
        if pattern.search(combined):
            return label
    jf = (job_type_field or "").lower().replace("-", "_").replace(" ", "_")
    if jf:
        return jf
    return None


def detect_contractor_possible(text: str, employment: str | None) -> bool | None:
    if employment in ("contract", "freelance", "b2b", "hourly", "project"):
        return True
    if re.search(r"\b(?:contractor|b2b|freelance|1099)\b", text or "", re.I):
        return True
    if re.search(r"\bonly (?:full[- ]?time )?employees?\b", text or "", re.I):
        return False
    return None