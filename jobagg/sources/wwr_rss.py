from __future__ import annotations

import feedparser

from jobagg.models import Job
from jobagg.sources.base import JobCollector

WWR_FEEDS = [
    "https://weworkremotely.com/categories/remote-programming-jobs.rss",
    "https://weworkremotely.com/categories/remote-full-stack-programming-jobs.rss",
    "https://weworkremotely.com/categories/remote-back-end-programming-jobs.rss",
]


class WWRCollector(JobCollector):
    name = "wwr"

    def collect(self) -> list[Job]:
        jobs: list[Job] = []
        seen: set[str] = set()
        for feed_url in WWR_FEEDS:
            parsed = feedparser.parse(feed_url)
            for entry in parsed.entries:
                link = entry.get("link") or ""
                if not link or link in seen:
                    continue
                seen.add(link)
                title = entry.get("title") or ""
                company = ""
                if ":" in title:
                    company, title = [p.strip() for p in title.split(":", 1)]
                summary = entry.get("summary") or entry.get("description") or ""
                jobs.append(
                    Job(
                        company=company or "Unknown",
                        title=title,
                        original_url=link,
                        employer_url=link,
                        publish_date=entry.get("published"),
                        remote_geography=summary[:300],
                        description_text=summary,
                        sources=[self.name],
                        source_ids={self.name: link},
                    )
                )
        return jobs