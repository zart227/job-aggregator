from __future__ import annotations

import feedparser
import urllib3

from jobagg.models import Job

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from jobagg.sources.base import JobCollector

JOBSPRESSO_FEEDS = [
    "https://jobspresso.com/feed/",
    "https://jobspresso.com/jobs/feed/",
    "https://jobspresso.co/jobs/feed/",
]


class JobspressoCollector(JobCollector):
    name = "jobspresso"

    def __init__(self, config, session=None):
        super().__init__(config, session)
        self.session.headers.update(
            {
                "Accept": "application/rss+xml, application/xml, text/xml, */*",
                "Accept-Language": "en-US,en;q=0.9",
                "User-Agent": (
                    "Mozilla/5.0 (compatible; job-aggregator/0.1; +https://github.com/zart227/job-aggregator)"
                ),
            }
        )

    def collect(self) -> list[Job]:
        last_error: Exception | None = None
        for feed_url in JOBSPRESSO_FEEDS:
            try:
                try:
                    resp = self.session.get(feed_url, timeout=30, allow_redirects=True)
                except Exception:
                    resp = self.session.get(feed_url, timeout=30, allow_redirects=True, verify=False)
                if resp.status_code == 403:
                    continue
                resp.raise_for_status()
                parsed = feedparser.parse(resp.content)
                if not parsed.entries:
                    continue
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
            except Exception as exc:
                last_error = exc
                continue
        if last_error:
            raise last_error
        return []