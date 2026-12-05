from __future__ import annotations

from jobagg.models import Job
from jobagg.sources.base import JobCollector


class ArbeitnowCollector(JobCollector):
    name = "arbeitnow"
    API = "https://www.arbeitnow.com/api/job-board-api"

    def collect(self) -> list[Job]:
        resp = self.session.get(self.API, timeout=30)
        resp.raise_for_status()
        items = resp.json().get("data") or []
        jobs = []
        for raw in items:
            is_remote = bool(raw.get("remote"))
            if not is_remote:
                continue
            location = (raw.get("location") or "").strip()
            url = raw.get("url") or ""
            jobs.append(
                Job(
                    company=raw.get("company_name") or "Unknown",
                    title=raw.get("title") or "",
                    original_url=url,
                    employer_url=url,
                    publish_date=raw.get("created_at"),
                    remote_geography=location or "remote",
                    source_remote=True,
                    description_text=raw.get("description") or "",
                    sources=[self.name],
                    source_ids={self.name: str(raw.get("slug") or url)},
                )
            )
        return jobs