from __future__ import annotations

from jobagg.models import Job
from jobagg.normalize import employer_url_from_application
from jobagg.sources.base import JobCollector


class RemoteOKCollector(JobCollector):
    name = "remoteok"
    API = "https://remoteok.com/api"

    def collect(self) -> list[Job]:
        resp = self.session.get(self.API, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, list):
            return []
        jobs = []
        for raw in data:
            if not isinstance(raw, dict) or raw.get("id") in (None, "ok"):
                continue
            url = raw.get("url") or raw.get("apply_url") or ""
            employer = employer_url_from_application(url, url)
            loc = raw.get("location") or ""
            sal = "Не раскрыта"
            if raw.get("salary_min") or raw.get("salary_max"):
                sal = f"{raw.get('salary_min')}-{raw.get('salary_max')}"
            jobs.append(
                Job(
                    company=raw.get("company") or "Unknown",
                    title=raw.get("position") or raw.get("title") or "",
                    original_url=employer,
                    employer_url=employer,
                    publish_date=raw.get("date"),
                    remote_geography=loc,
                    salary=sal,
                    description_text=(raw.get("description") or "")
                    + " "
                    + " ".join(str(t) for t in (raw.get("tags") or [])),
                    sources=[self.name],
                    source_ids={self.name: str(raw.get("id"))},
                )
            )
        return jobs