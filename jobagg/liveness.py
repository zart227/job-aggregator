from __future__ import annotations

import re

import requests

from jobagg.models import utc_now_iso
from jobagg.store import JobStore, default_db_path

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
        # Heuristic: landed on generic listing after redirect from specific job
        if url.lower() not in final and "/job" not in final:
            return False, "redirect to listing"

    return True, "ok"


def check_jobs_liveness(store: JobStore, limit: int | None = None) -> dict[str, int]:
    rows = store.conn.execute("SELECT dedup_key, employer_url, original_url FROM jobs").fetchall()
    stats = {"checked": 0, "live": 0, "dead": 0}
    for i, row in enumerate(rows):
        if limit is not None and i >= limit:
            break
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


def run_check_live(db_path: str | None = None, limit: int | None = None) -> dict[str, int]:
    path = db_path or str(default_db_path())
    store = JobStore(path)
    try:
        return check_jobs_liveness(store, limit=limit)
    finally:
        store.close()