from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from jobagg.config import load_config
from jobagg.models import Job


def marketplace_config(config: dict[str, Any] | None = None) -> dict[str, Any]:
    config = config or load_config()
    return config.get("talent_marketplaces") or {}


def is_talent_marketplace(job: Job, config: dict[str, Any] | None = None) -> bool:
    cfg = marketplace_config(config)
    if not cfg.get("enabled", True):
        return False
    names = [n.lower() for n in cfg.get("company_names") or []]
    domains = [d.lower() for d in cfg.get("domains") or []]
    company = (job.company or "").lower()
    for n in names:
        if n in company:
            return True
    for url in (job.employer_url, job.original_url):
        if not url:
            continue
        host = urlparse(url).netloc.lower().removeprefix("www.")
        for d in domains:
            if host == d or host.endswith("." + d):
                return True
    blob = f"{job.company} {job.description_text or ''}".lower()
    for pat in cfg.get("url_patterns") or []:
        if re.search(pat, blob, re.I):
            return True
    return False


def apply_source_type(job: Job, config: dict[str, Any] | None = None) -> None:
    if is_talent_marketplace(job, config):
        job.source_type = "talent_marketplace"
    else:
        job.source_type = job.source_type or "job_board"