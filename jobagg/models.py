from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime  # noqa: F401 — used by utc_now_iso via timeutil in callers
from typing import Any


GEO_CLASSES = (
    "worldwide",
    "international_contractor",
    "emea_europe",
    "us_only",
    "country_restricted",
    "unknown",
)


@dataclass
class Job:
    company: str
    title: str
    original_url: str
    employer_url: str = ""
    publish_date: str | None = None
    employer_country: str | None = None
    remote_geography: str | None = None
    location_restrictions: list[str] | None = None
    geo_class: str = "unknown"
    geo_detail: str = ""
    vietnam_listed: bool = False
    workable_from_vietnam: bool | None = None
    stack: list[str] = field(default_factory=list)
    tech_category: str | None = None
    level: str | None = None
    required_experience: str | None = None
    salary: str = "Не раскрыта"
    salary_currency: str | None = None
    salary_gross_net: str | None = None
    employment_type: str | None = None
    hours_per_week: str | None = None
    english_requirement: str | None = None
    work_permit_required: bool | None = None
    contractor_possible: bool | None = None
    responsibilities: str = ""
    key_requirements: str = ""
    description_text: str = ""
    fit_reason: str = ""
    score: int | None = None
    score_bucket: str | None = None
    last_checked_at: str | None = None
    is_live: bool | None = None
    sources: list[str] = field(default_factory=list)
    source_ids: dict[str, str] = field(default_factory=dict)
    source_type: str = "job_board"  # job_board | talent_marketplace
    source_remote: bool | None = None
    expiry_date: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["stack"] = list(self.stack)
        d["sources"] = list(self.sources)
        d["source_ids"] = dict(self.source_ids)
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Job:
        allowed = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        filtered = {k: v for k, v in data.items() if k in allowed}
        if "stack" in filtered and filtered["stack"] is None:
            filtered["stack"] = []
        if "sources" in filtered and filtered["sources"] is None:
            filtered["sources"] = []
        return cls(**filtered)


def utc_now_iso() -> str:
    from jobagg.timeutil import utc_now_iso as _iso

    return _iso()