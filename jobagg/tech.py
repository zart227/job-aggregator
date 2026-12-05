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


def match_all_categories(text: str, config: dict[str, Any] | None = None) -> set[str]:
    config = config or load_config()
    patterns = compile_keyword_patterns(config)
    found: set[str] = set()
    for cat, pats in patterns.items():
        if any(p.search(text or "") for p in pats):
            found.add(cat)
    return found


def role_technology_text(job, config: dict[str, Any] | None = None) -> str:
    from jobagg.description import job_stack_text

    return job_stack_text(job)


def low_weight_categories(config: dict[str, Any] | None = None) -> set[str]:
    config = config or load_config()
    rf = config.get("role_filter") or {}
    return set(rf.get("low_weight_gate_categories") or ["other_backend"])


def candidate_stack_patterns(config: dict[str, Any] | None = None) -> list[re.Pattern]:
    config = config or load_config()
    raw = config.get("profile_stack_keywords") or []
    patterns: list[re.Pattern] = []
    for item in raw:
        try:
            patterns.append(re.compile(item, re.I))
        except re.error:
            patterns.append(re.compile(re.escape(item), re.I))
    if patterns:
        return patterns
    # Fallback from profile stack names
    profile = config.get("profile", {})
    for key in ("primary_stacks", "practical_stacks", "growing_stacks"):
        for name in profile.get(key) or []:
            token = re.escape(name).replace(r"\.", r"\.?")
            patterns.append(re.compile(rf"\b{token}\b", re.I))
    patterns.append(re.compile(r"langchain|langgraph|\brag\b|\bllm\b", re.I))
    return patterns


def match_candidate_stack(text: str, config: dict[str, Any] | None = None) -> list[str]:
    hits: list[str] = []
    for pat in candidate_stack_patterns(config):
        m = pat.search(text or "")
        if m:
            label = m.group(0)
            if label not in hits:
                hits.append(label)
    return hits


def match_technologies_in_role_text(
    job, config: dict[str, Any] | None = None
) -> tuple[list[str], str | None, float]:
    text = role_technology_text(job, config)
    return match_technologies(text, config)


def job_matches_search(text: str, queries: list[str]) -> bool:
    if not queries:
        return True
    blob = (text or "").lower()
    return any(q.lower() in blob for q in queries)