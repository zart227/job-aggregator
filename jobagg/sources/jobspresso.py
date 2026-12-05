from __future__ import annotations

import feedparser

from jobagg.models import Job
from jobagg.sources.base import JobCollector


class JobspressoCollector(JobCollector):
    name = "jobspresso"
    FEED = "https://jobspresso.co/jobs/feed/"

    def collect(self) -> list[Job]:
        resp = self.session.get(self.FEED, timeout=30)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
        jobs = []
        for entry in parsed.entries:
            link = entry.get("link") or ""
            jobs.append(
                Job(
                    company=entry.get("author") or "Unknown",
                    title=entry.get("title") or "",
                    original_url=link,
                    employer_url=link,
                    publish_date=entry.get("published"),
                    description_text=entry.get("summary") or "",
                    sources=[self.name],
                    source_ids={self.name: link},
                )
            )
        return jobs