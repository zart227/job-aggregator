from __future__ import annotations

import time

import requests

from jobagg.models import Job
from jobagg.sources.base import JobCollector


class GetmatchCollector(JobCollector):
    name = "getmatch"
    API = "https://getmatch.ru/api/offers"

    def collect(self) -> list[Job]:
        cfg = self.config.get("sources", {}).get("getmatch", {})
        max_pages = int(cfg.get("max_pages", 2))
        queries = ["python", "django", "laravel", "remote"]
        jobs: list[Job] = []
        seen: set[str] = set()
        for q in queries:
            for page in range(1, max_pages + 1):
                params = {"q": q, "page": page}
                resp = self._get_with_retries(self.API, params=params)
                payload = resp.json()
                offers = payload.get("offers") or payload.get("data") or []
                if not offers:
                    break
                for raw in offers:
                    oid = str(raw.get("id") or "")
                    if oid in seen:
                        continue
                    seen.add(oid)
                    url = raw.get("url") or f"https://getmatch.ru/offers/{oid}"
                    jobs.append(
                        Job(
                            company=raw.get("company_name") or raw.get("company") or "Unknown",
                            title=raw.get("position") or raw.get("title") or "",
                            original_url=url,
                            employer_url=url,
                            remote_geography=raw.get("location") or "",
                            salary=raw.get("salary") or "Не раскрыта",
                            description_text=raw.get("description") or raw.get("short_description") or "",
                            sources=[self.name],
                            source_ids={self.name: oid},
                        )
                    )
        return jobs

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