from __future__ import annotations

import logging
import time
from typing import Any

import requests

from jobagg.models import Job
from jobagg.sources.base import JobCollector

logger = logging.getLogger(__name__)
BASE_URL = "https://getmatch.ru"


class GetmatchCollector(JobCollector):
    name = "getmatch"
    API = f"{BASE_URL}/api/offers"

    def collect(self) -> list[Job]:
        cfg = self.config.get("sources", {}).get("getmatch", {})
        max_pages = int(cfg.get("max_pages", 2))
        queries = ["python", "django", "laravel", "remote"]
        jobs: list[Job] = []
        seen: set[str] = set()
        map_errors = 0
        for q in queries:
            for page in range(1, max_pages + 1):
                try:
                    resp = self._get_with_retries(self.API, params={"q": q, "page": page})
                    payload = resp.json()
                except Exception as exc:
                    logger.exception("getmatch fetch failed q=%s page=%s: %s", q, page, exc)
                    break
                offers = payload.get("offers") or payload.get("data") or []
                if not offers:
                    break
                for raw in offers:
                    if not isinstance(raw, dict):
                        continue
                    oid = str(raw.get("id") or raw.get("slug") or "")
                    if oid in seen:
                        continue
                    try:
                        job = self._map_offer(raw, oid)
                    except Exception as exc:
                        map_errors += 1
                        logger.warning("getmatch map error id=%s: %s", oid, exc)
                        continue
                    seen.add(oid)
                    jobs.append(job)
        if map_errors:
            logger.info("getmatch skipped %s malformed offers", map_errors)
        return jobs

    def _map_offer(self, raw: dict[str, Any], oid: str) -> Job:
        company = self._company_name(raw)
        title = raw.get("position") or raw.get("title") or ""
        url = self._abs_url(raw.get("url") or f"/vacancies/{oid}")
        salary = self._salary(raw)
        description = self._description(raw)
        loc_text, restrictions = self._location(raw)
        publish = raw.get("published_at") or raw.get("pub_date") or raw.get("created_at")
        remote = raw.get("remote")
        if remote is None:
            remote = bool(raw.get("is_remote"))
        return Job(
            company=company,
            title=title,
            original_url=url,
            employer_url=url,
            publish_date=publish,
            remote_geography=loc_text,
            location_restrictions=restrictions,
            salary=salary,
            description_text=description,
            source_remote=bool(remote) if remote is not None else None,
            sources=[self.name],
            source_ids={self.name: oid},
        )

    @staticmethod
    def _company_name(raw: dict[str, Any]) -> str:
        company = raw.get("company")
        if isinstance(company, dict):
            return str(company.get("name") or "Unknown")
        if isinstance(company, str):
            return company
        return str(raw.get("company_name") or "Unknown")

    @staticmethod
    def _abs_url(url: str) -> str:
        if not url:
            return BASE_URL
        if url.startswith("http"):
            return url
        if url.startswith("/"):
            return f"{BASE_URL}{url}"
        return f"{BASE_URL}/{url}"

    @staticmethod
    def _salary(raw: dict[str, Any]) -> str:
        for key in (
            "salary_display_full",
            "salary_display_short",
            "salary_display",
            "salary",
        ):
            val = raw.get(key)
            if val:
                return str(val)
        lo, hi = raw.get("salary_min"), raw.get("salary_max")
        if lo or hi:
            return f"{lo}-{hi}"
        return "Не раскрыта"

    @staticmethod
    def _description(raw: dict[str, Any]) -> str:
        return (
            raw.get("offer_description")
            or raw.get("description")
            or raw.get("short_description")
            or ""
        )

    @staticmethod
    def _location(raw: dict[str, Any]) -> tuple[str, list[str] | None]:
        items = raw.get("location_items") or []
        names: list[str] = []
        for item in items:
            if isinstance(item, dict):
                names.append(str(item.get("name") or item.get("title") or item))
            else:
                names.append(str(item))
        if names:
            return ", ".join(names), names
        loc = raw.get("location") or ""
        if loc:
            return str(loc), None
        return "", None

    def _get_with_retries(self, url: str, params: dict, attempts: int = 3) -> requests.Response:
        delay = 2.0
        last_exc: Exception | None = None
        for attempt in range(attempts):
            try:
                resp = self.session.get(url, params=params, timeout=45)
                resp.raise_for_status()
                return resp
            except (requests.Timeout, requests.ConnectionError) as exc:
                last_exc = exc
                if attempt + 1 < attempts:
                    time.sleep(delay)
                    delay *= 2
        assert last_exc is not None
        raise last_exc