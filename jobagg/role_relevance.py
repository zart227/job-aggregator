from __future__ import annotations

import re
from typing import Any

from jobagg.config import load_config
from jobagg.models import Job


def _compile_list(patterns: list[str]) -> list[re.Pattern]:
    out: list[re.Pattern] = []
    for p in patterns:
        try:
            out.append(re.compile(p, re.I))
        except re.error:
            out.append(re.compile(re.escape(p), re.I))
    return out


def role_filter_config(config: dict[str, Any] | None = None) -> dict[str, Any]:
    config = config or load_config()
    return config.get("role_filter") or {}


def role_match_text(job: Job, include_description_fallback: bool = True) -> str:
    """Title + requirements fields; avoid full boilerplate unless no structured fields."""
    parts = [job.title or "", job.key_requirements or "", job.responsibilities or ""]
    text = " ".join(p.strip() for p in parts if p and p.strip())
    if not text and include_description_fallback:
        text = job.description_text or ""
    return text


def is_software_dev_role(job: Job, config: dict[str, Any] | None = None) -> tuple[bool, str]:
    config = config or load_config()
    rf = role_filter_config(config)
    include = _compile_list(rf.get("include_title_patterns") or [])
    exclude = _compile_list(rf.get("exclude_title_patterns") or [])

    title = job.title or ""
    reqs = f"{job.key_requirements or ''} {job.responsibilities or ''}".strip()

    for pat in exclude:
        if pat.search(title):
            return False, f"excluded_title:{pat.pattern[:40]}"

    in_title = any(pat.search(title) for pat in include)
    in_reqs = any(pat.search(reqs) for pat in include) if reqs else False

    if not in_title and not in_reqs:
        return False, "no_dev_signal_in_title_or_requirements"

    for pat in exclude:
        if pat.search(reqs):
            return False, f"excluded_requirements:{pat.pattern[:40]}"

    return True, "dev_role_ok"