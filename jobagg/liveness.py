from __future__ import annotations

import re
from typing import Any

import requests

from jobagg.config import load_config
from jobagg.dedup import dedup_key
from jobagg.eligibility import is_apply_candidate
from jobagg.store import JobStore, default_db_path
from jobagg.timeutil import utc_now_iso

CLOSED_MARKERS = [
    re.compile(r"no longer accepting applications", re.I),
    re.compile(r"position (?:has been )?filled", re.I),
    re.compile(r"job (?:is )?closed", re.I),
    re.compile(r"this job posting is no longer available", re.I),
]

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "job-aggregator/0.1 (+https://github.com/job-aggregator)"})


def check_url_live(url: str, timeout: int = 15) -> tuple[bool, str]:
    if not url:
        return False, "empty url"
    try:
        resp = SESSION.get(url, timeout=timeout, allow_redirects=True)
    except requests.RequestException as exc:
        return False, f"request error: {exc}"

    if resp.status_code == 404:
        return False, "http 404"
    if resp.status_code >= 400:
        return False, f"http {resp.status_code}"

    text = resp.text[:50000]
    for marker in CLOSED_MARKERS:
        if marker.search(text):
            return False, "closed marker in body"

    final = resp.url.lower()
    if any(x in final for x in ("/jobs", "/careers", "/search")) and resp.status_code in (200, 302):
        if url.lower() not in final and "/job" not in final:
            return False, "redirect to listing"

    return True, "ok"


def check_jobs_liveness(
    store: JobStore,
    limit: int | None = None,
    *,
    apply_candidates_only: bool = True,
    config_path: str | None = None,
) -> dict[str, Any]:
    config = load_config(config_path)
    all_rows = store.conn.execute(
        "SELECT dedup_key, employer_url, original_url FROM jobs"
    ).fetchall()

    if apply_candidates_only:
        candidate_keys: set[str] = set()
        for job in store.list_jobs():
            if not is_apply_candidate(job, config):
                continue
            url = job.employer_url or job.original_url
            candidate_keys.add(dedup_key(job.company, job.title, url))
        rows_to_check = [r for r in all_rows if r["dedup_key"] in candidate_keys]
    else:
        rows_to_check = list(all_rows)

    if limit is not None:
        rows_to_check = rows_to_check[:limit]

    stats: dict[str, Any] = {"checked": 0, "live": 0, "dead": 0, "targets": len(rows_to_check)}
    for row in rows_to_check:
        url = row["employer_url"] or row["original_url"]
        live, _reason = check_url_live(url)
        checked = utc_now_iso()
        store.update_liveness(row["dedup_key"], live, checked)
        stats["checked"] += 1
        if live:
            stats["live"] += 1
        else:
            stats["dead"] += 1
    return stats


def run_check_live(
    db_path: str | None = None,
    limit: int | None = None,
    *,
    apply_candidates_only: bool = True,
    config_path: str | None = None,
) -> dict[str, Any]:
    config = load_config(config_path)
    path = db_path or str(default_db_path(config))
    store = JobStore(path)
    try:
        return check_jobs_liveness(
            store,
            limit=limit,
            apply_candidates_only=apply_candidates_only,
            config_path=config_path,
        )
    finally:
        store.close()