from __future__ import annotations

import json
from pathlib import Path

from jobagg.models import Job
from jobagg.sources.base import JobCollector


class JsonFileCollector(JobCollector):
    """Import jobs exported from LinkedIn, hh, Upwork, etc."""

    name = "json_import"

    def __init__(self, config: dict, path: Path):
        super().__init__(config)
        self.path = path
        self.name = f"import:{path.stem}"

    def collect(self) -> list[Job]:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("jobs") or data.get("items") or []
        jobs = []
        for raw in data:
            if not isinstance(raw, dict):
                continue
            jobs.append(
                Job(
                    company=raw.get("company") or "Unknown",
                    title=raw.get("title") or "",
                    original_url=raw.get("original_url") or raw.get("url") or "",
                    employer_url=raw.get("employer_url") or raw.get("original_url") or raw.get("url") or "",
                    publish_date=raw.get("publish_date"),
                    remote_geography=raw.get("remote_geography") or "",
                    description_text=raw.get("description_text") or raw.get("description") or "",
                    sources=[self.name],
                    source_ids={self.name: str(raw.get("id") or "")},
                )
            )
        return jobs