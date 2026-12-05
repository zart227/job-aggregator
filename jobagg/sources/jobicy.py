from __future__ import annotations

from jobagg.models import Job


def _as_str(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return str(value)


def _norm_employment(value) -> str | None:
    s = _as_str(value)
    if not s:
        return None
    return s.lower().replace(" ", "_").replace("-", "_")
from jobagg.normalize import employer_url_from_application
from jobagg.sources.base import JobCollector


class JobicyCollector(JobCollector):
    name = "jobicy"
    API = "https://jobicy.com/api/v2/remote-jobs"

    def collect(self) -> list[Job]:
        resp = self.session.get(self.API, timeout=30)
        resp.raise_for_status()
        payload = resp.json()
        items = payload.get("jobs") if isinstance(payload, dict) else payload
        if not items:
            return []
        jobs = []
        for raw in items:
            url = raw.get("url") or raw.get("jobUrl") or ""
            employer = employer_url_from_application(url, url)
            jobs.append(
                Job(
                    company=raw.get("companyName") or raw.get("company") or "Unknown",
                    title=raw.get("jobTitle") or raw.get("title") or "",
                    original_url=employer,
                    employer_url=employer,
                    publish_date=raw.get("pubDate"),
                    remote_geography=raw.get("jobGeo") or "",
                    level=_as_str(raw.get("jobLevel")),
                    employment_type=_norm_employment(raw.get("jobType")),
                    salary=raw.get("salary") or "Не раскрыта",
                    description_text=raw.get("jobDescription") or raw.get("description") or "",
                    sources=[self.name],
                    source_ids={self.name: str(raw.get("id") or url)},
                )
            )
        return jobs