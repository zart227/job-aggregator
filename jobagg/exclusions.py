from __future__ import annotations

import re

CLEARANCE_PATTERNS = [
    re.compile(r"\bsecurity clearance\b", re.I),
    re.compile(r"\b(?:active )?(?:secret|top secret|ts\/sci|public trust)\s+clearance\b", re.I),
    re.compile(r"\bclearance required\b", re.I),
    re.compile(r"\b(?:dod|government) clearance\b", re.I),
]


def requires_security_clearance(text: str) -> bool:
    return any(p.search(text or "") for p in CLEARANCE_PATTERNS)