from __future__ import annotations

import re
from typing import Any

from jobagg.config import load_config
from jobagg.marketplace import is_talent_marketplace
from jobagg.models import Job
from jobagg.role_relevance import is_software_dev_role
from jobagg.seniority import detect_seniority

JUNIOR_ENTRY_TITLE = re.compile(
    r"(?:\bjunior\b(?!\s*\+)|\bintern\b|\bстажер\b|\bстажёр\b|\btrainee\b|\bgraduate\b)",
    re.I,
)


def _seniority_cfg(config: dict[str, Any]) -> dict[str, Any]:
    return config.get("seniority_levels") or {}


def is_junior_entry_job(job: Job, config: dict[str, Any] | None = None) -> bool:
    config = config or load_config()
    title = job.title or ""
    if JUNIOR_ENTRY_TITLE.search(title):
        return True
    level, _ = detect_seniority(title, job.level or "", "")
    return level in ("junior", "intern")


def is_senior_job(job: Job) -> bool:
    if (job.level or "").lower() == "senior":
        return True
    level, _ = detect_seniority(job.title or "", job.level or "", "")
    return level == "senior"


def apply_geo_ok(job: Job) -> bool:
    if job.vietnam_listed:
        return True
    return job.geo_class in ("worldwide", "international_contractor")


def passes_role_gate(job: Job, config: dict[str, Any] | None = None) -> bool:
    ok, _ = is_software_dev_role(job, config)
    return ok


def is_apply_candidate(job: Job, config: dict[str, Any] | None = None) -> bool:
    config = config or load_config()
    threshold = int(config.get("digest", {}).get("apply_score_threshold", 70))
    sc = _seniority_cfg(config)
    if is_talent_marketplace(job, config) or (job.source_type == "talent_marketplace"):
        return False
    if job.score is None or job.score < threshold:
        return False
    if job.score_bucket == "excluded":
        return False
    if job.is_live is False:
        return False
    if not apply_geo_ok(job):
        return False
    if not passes_role_gate(job, config):
        return False
    if is_senior_job(job):
        return False
    if is_junior_entry_job(job, config) and not sc.get("allow_junior_in_apply", False):
        return False
    return True


def is_top_middle_list_job(job: Job, config: dict[str, Any] | None = None) -> bool:
    config = config or load_config()
    sc = _seniority_cfg(config)
    targets = {t.lower() for t in sc.get("target", [])}
    if job.is_live is False or job.score_bucket == "excluded":
        return False
    if job.source_type == "talent_marketplace" or is_talent_marketplace(job, config):
        return False
    if not passes_role_gate(job, config):
        return False
    if is_senior_job(job):
        return False
    if is_junior_entry_job(job, config) and not sc.get("allow_junior_in_top_middle", False):
        return False
    level = (job.level or "").lower()
    return level in targets or job.level in (None, "")