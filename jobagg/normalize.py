from __future__ import annotations

import re
from urllib.parse import urlparse, urlunparse

COMPANY_SUFFIXES = re.compile(
    r"\b(inc|incorporated|llc|ltd|limited|gmbh|ooo|ооо|corp|corporation|co)\b\.?",
    re.I,
)

AGGREGATOR_HOSTS = {
    "himalayas.app",
    "www.himalayas.app",
    "remotive.com",
    "www.remotive.com",
    "remoteok.com",
    "www.remoteok.com",
    "weworkremotely.com",
    "jobicy.com",
    "www.jobicy.com",
    "arbeitnow.com",
    "www.arbeitnow.com",
    "workingnomads.com",
    "www.workingnomads.com",
    "jobspresso.co",
    "www.jobspresso.co",
    "career.habr.com",
    "getmatch.ru",
    "www.getmatch.ru",
}


def normalize_company(name: str) -> str:
    if not name:
        return ""
    s = name.lower().strip()
    s = COMPANY_SUFFIXES.sub("", s)
    s = re.sub(r"[^\w\s]", " ", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def normalize_title(title: str) -> str:
    if not title:
        return ""
    s = title.lower().strip()
    s = re.sub(r"[^\w\s+#]", " ", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def canonicalize_url(url: str) -> str:
    if not url:
        return ""
    url = url.strip()
    try:
        p = urlparse(url)
    except Exception:
        return url.lower()
    scheme = (p.scheme or "https").lower()
    netloc = p.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    path = p.path.rstrip("/") or ""
    # Drop common tracking query params
    return urlunparse((scheme, netloc, path, "", "", "")).lower()


def employer_url_from_application(
    application_url: str, aggregator_page_url: str = ""
) -> str:
    """Prefer direct employer/ATS URL over aggregator listing."""
    for candidate in (application_url, aggregator_page_url):
        if not candidate:
            continue
        host = urlparse(candidate).netloc.lower().removeprefix("www.")
        if host and host not in AGGREGATOR_HOSTS:
            return candidate
    return application_url or aggregator_page_url


def is_aggregator_host(url: str) -> bool:
    if not url:
        return False
    host = urlparse(url).netloc.lower().removeprefix("www.")
    return host in AGGREGATOR_HOSTS


def merge_job_records(a: dict, b: dict) -> dict:
    """Merge duplicate job dicts from different sources."""
    out = dict(a)
    sources = list(dict.fromkeys((a.get("sources") or []) + (b.get("sources") or [])))
    out["sources"] = sources
    sids = dict(a.get("source_ids") or {})
    sids.update(b.get("source_ids") or {})
    out["source_ids"] = sids
    # Prefer employer URL
    for key in ("employer_url", "original_url"):
        if not out.get(key) and b.get(key):
            out[key] = b[key]
    for key in (
        "description_text",
        "responsibilities",
        "key_requirements",
        "salary",
        "remote_geography",
        "publish_date",
    ):
        if (not out.get(key) or out.get(key) == "Не раскрыта") and b.get(key):
            out[key] = b[key]
    return out