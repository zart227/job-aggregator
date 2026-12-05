from __future__ import annotations

from jobagg.models import Job
from jobagg.normalize import employer_url_from_application
from jobagg.sources.base import JobCollector


class RemotiveCollector(JobCollector):
    name = "remotive"
    API = "https://remotive.com/api/remote-jobs"

    def collect(self) -> list[Job]:
        resp = self.session.get(self.API, timeout=30)
        resp.raise_for_status()
        items = resp.json().get("jobs") or []
        jobs = []
        for raw in items:
            url = raw.get("url") or ""
            employer = employer_url_from_application(raw.get("apply_url") or url, url)
            jobs.append(
                Job(
                    company=raw.get("company_name") or "Unknown",
                    title=raw.get("title") or "",
                    original_url=employer,
                    employer_url=employer,
                    publish_date=raw.get("publication_date"),
                    remote_geography=(raw.get("candidate_required_location") or raw.get("job_region") or "").strip(),
                    salary=raw.get("salary") or "Не раскрыта",
                    employment_type=(raw.get("job_type") or "").lower().replace("-", "_") or None,
                    description_text=raw.get("description") or "",
                    sources=[self.name],
                    source_ids={self.name: str(raw.get("id") or "")},
                )
            )
        return jobs