from __future__ import annotations

from typing import Any

from jobagg.models import Job
from jobagg.normalize import employer_url_from_application
from jobagg.sources.base import JobCollector


class HimalayasCollector(JobCollector):
    name = "himalayas"
    API = "https://himalayas.app/jobs/api"

    def collect(self) -> list[Job]:
        src_cfg = self.config.get("sources", {}).get("himalayas", {})
        max_pages = int(src_cfg.get("max_pages", 3))
        page_size = int(src_cfg.get("page_size", 50))
        queries = self._queries()
        jobs: list[Job] = []
        seen: set[str] = set()

        for q in queries:
            for page in range(max_pages):
                params: dict[str, Any] = {"limit": page_size, "offset": page * page_size}
                if q:
                    params["q"] = q
                resp = self.session.get(self.API, params=params, timeout=30)
                resp.raise_for_status()
                payload = resp.json()
                items = payload.get("jobs") if isinstance(payload, dict) else payload
                if not isinstance(items, list):
                    items = []
                if isinstance(payload, dict) and not items:
                    items = payload.get("results") or []
                if not items:
                    break
                for raw in items:
                    job = self._map(raw)
                    if job.original_url in seen:
                        continue
                    seen.add(job.original_url)
                    jobs.append(job)
        return jobs

    def _queries(self) -> list[str]:
        sq = self.config.get("search_queries") or {}
        out: list[str] = [""]
        for lang_queries in sq.values():
            out.extend(lang_queries[:3])
        return list(dict.fromkeys(out))[:8]

    def _map(self, raw: dict) -> Job:
        company = raw.get("companyName") or raw.get("company") or "Unknown"
        title = raw.get("title") or ""
        app_link = raw.get("applicationLink") or raw.get("url") or ""
        guid = raw.get("guid") or ""
        page_url = raw.get("jobUrl") or raw.get("slug") or ""
        if not page_url and guid:
            page_url = f"https://himalayas.app/jobs/{guid}"
        if page_url and not page_url.startswith("http"):
            page_url = f"https://himalayas.app/jobs/{page_url}"
        employer = employer_url_from_application(app_link, page_url)
        canonical = employer or page_url or f"himalayas:{guid}"
        restrictions = raw.get("locationRestrictions")
        if restrictions is None:
            restriction_list = None
        else:
            restriction_list = list(restrictions)
        geo_text = ", ".join(restriction_list) if restriction_list else raw.get("location") or ""
        salary = self._salary(raw)
        return Job(
            company=company,
            title=title,
            original_url=canonical,
            employer_url=employer or canonical,
            publish_date=raw.get("pubDate") or raw.get("publishedAt"),
            remote_geography=geo_text,
            location_restrictions=restriction_list,
            geo_class="unknown",
            stack=[],
            level=raw.get("seniority"),
            salary=salary,
            employment_type=(raw.get("employmentType") or "").lower().replace(" ", "_") or None,
            description_text=raw.get("description") or raw.get("excerpt") or "",
            sources=[self.name],
            source_ids={self.name: str(raw.get("id") or raw.get("slug") or "")},
            expiry_date=raw.get("expiryDate"),
        )

    def _salary(self, raw: dict) -> str:
        cur = raw.get("currency") or ""
        lo, hi = raw.get("minSalary"), raw.get("maxSalary")
        if lo or hi:
            return f"{cur} {lo}-{hi}".strip()
        return "Не раскрыта"