from __future__ import annotations

from jobagg.models import Job
from jobagg.sources.base import JobCollector


class WorkingNomadsCollector(JobCollector):
    name = "workingnomads"
    API = "https://www.workingnomads.com/api/exposed_jobs/"

    def collect(self) -> list[Job]:
        resp = self.session.get(self.API, timeout=30)
        resp.raise_for_status()
        items = resp.json()
        if not isinstance(items, list):
            return []
        jobs = []
        for raw in items:
            url = raw.get("url") or ""
            jobs.append(
                Job(
                    company=raw.get("company_name") or raw.get("company") or "Unknown",
                    title=raw.get("title") or "",
                    original_url=url,
                    employer_url=url,
                    publish_date=raw.get("pub_date"),
                    description_text=raw.get("description") or "",
                    sources=[self.name],
                    source_ids={self.name: str(raw.get("id") or url)},
                )
            )
        return jobs