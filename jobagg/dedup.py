from __future__ import annotations

from jobagg.normalize import (
    canonicalize_url,
    merge_job_records,
    normalize_company,
    normalize_title,
)


def dedup_key(company: str, title: str, url: str) -> str:
    return "|".join(
        [
            normalize_company(company),
            normalize_title(title),
            canonicalize_url(url),
        ]
    )


def deduplicate_jobs(jobs: list[dict]) -> list[dict]:
    merged: dict[str, dict] = {}
    for job in jobs:
        url = job.get("employer_url") or job.get("original_url") or ""
        key = dedup_key(job.get("company", ""), job.get("title", ""), url)
        if key in merged:
            merged[key] = merge_job_records(merged[key], job)
        else:
            merged[key] = job
    return list(merged.values())