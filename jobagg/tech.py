from __future__ import annotations

import re
from typing import Any

from jobagg.config import enabled_categories, load_config


def compile_keyword_patterns(config: dict[str, Any] | None = None) -> dict[str, list[re.Pattern]]:
    config = config or load_config()
    keywords = config.get("technology_keywords") or {}
    cats = enabled_categories(config)
    out: dict[str, list[re.Pattern]] = {}
    for cat, patterns in keywords.items():
        if cat not in cats:
            continue
        compiled = []
        for p in patterns:
            try:
                compiled.append(re.compile(p, re.I))
            except re.error:
                compiled.append(re.compile(re.escape(p), re.I))
        out[cat] = compiled
    return out


def match_technologies(
    text: str, config: dict[str, Any] | None = None
) -> tuple[list[str], str | None, float]:
    """Returns (matched stacks, primary category, category weight)."""
    config = config or load_config()
    cats = enabled_categories(config)
    patterns = compile_keyword_patterns(config)
    matched: list[str] = []
    best_cat: str | None = None
    best_weight = 0.0
    blob = text or ""

    for cat, pats in patterns.items():
        for pat in pats:
            if pat.search(blob):
                label = pat.pattern.replace("\\b", "").replace("\\", "")[:40]
                if label not in matched:
                    matched.append(label)
                w = float(cats[cat].get("weight", 0.5))
                if w > best_weight:
                    best_weight = w
                    best_cat = cat
                break

    return matched, best_cat, best_weight


def job_matches_search(text: str, queries: list[str]) -> bool:
    if not queries:
        return True
    blob = (text or "").lower()
    return any(q.lower() in blob for q in queries)