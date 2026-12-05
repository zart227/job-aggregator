from __future__ import annotations

import re
from typing import Any

from jobagg.config import load_config
from jobagg.description import job_stack_text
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
    """Title + requirements; for scoring/tech prefer job_stack_text."""
    if include_description_fallback:
        return job_stack_text(job)
    parts = [job.title or "", job.key_requirements or "", job.responsibilities or ""]
    return " ".join(p.strip() for p in parts if p and p.strip())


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
    body_head = job_stack_text(job)
    in_body = any(pat.search(body_head) for pat in include) if body_head else False

    if not in_title and not in_reqs and not in_body:
        return False, "no_dev_signal_in_title_or_body"

    for pat in exclude:
        if pat.search(reqs):
            return False, f"excluded_requirements:{pat.pattern[:40]}"

    return True, "dev_role_ok"