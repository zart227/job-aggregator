from __future__ import annotations

from typing import Any

from jobagg.config import load_config
from jobagg.employment import detect_contractor_possible, detect_employment_type
from jobagg.english import detect_english_requirement
from jobagg.geo import classify_geo, workable_from_vietnam
from jobagg.hours import detect_hours
from jobagg.models import Job
from jobagg.salary import parse_salary
from jobagg.seniority import detect_seniority
from jobagg.tech import match_technologies


def enrich_job(job: Job, config: dict[str, Any] | None = None, restriction_list: list[str] | None = None) -> Job:
    config = config or load_config()
    undisclosed = config.get("salary_preferences", {}).get("undisclosed_label", "Не раскрыта")
    text = " ".join(
        filter(
            None,
            [
                job.title,
                job.description_text,
                job.key_requirements,
                job.responsibilities,
                job.remote_geography or "",
            ],
        )
    )

    geo_class, detail, vn_listed = classify_geo(
        location_text=job.remote_geography or "",
        restriction_list=restriction_list or job.location_restrictions,
        description=text,
        config=config,
    )
    job.geo_class = geo_class
    job.geo_detail = detail
    job.vietnam_listed = vn_listed
    job.workable_from_vietnam = workable_from_vietnam(geo_class, vn_listed)

    level, years = detect_seniority(job.title, job.level or "", text)
    job.level = level
    if years:
        job.required_experience = years

    raw_salary = job.salary
    if isinstance(raw_salary, dict):
        raw_salary = raw_salary.get("title") or raw_salary.get("display") or str(raw_salary)
    sal = parse_salary(
        raw_salary if raw_salary and raw_salary != undisclosed else job.description_text,
        undisclosed,
    )
    if raw_salary in (None, "", undisclosed) or job.salary == undisclosed:
        if sal["display"] != undisclosed:
            job.salary = sal["display"]
    elif isinstance(job.salary, dict):
        job.salary = sal["display"]
    job.salary_currency = sal.get("currency") or job.salary_currency
    job.salary_gross_net = sal.get("gross_net") or job.salary_gross_net

    job.hours_per_week = job.hours_per_week or detect_hours(text)
    job.english_requirement = job.english_requirement or detect_english_requirement(text)
    emp = detect_employment_type(text, job.employment_type or "")
    job.employment_type = emp or job.employment_type
    job.contractor_possible = job.contractor_possible if job.contractor_possible is not None else detect_contractor_possible(
        text, job.employment_type
    )

    stacks, cat, _w = match_technologies(text, config)
    if stacks:
        job.stack = stacks
    if cat:
        job.tech_category = cat

    if job.work_permit_required is None and geo_class == "us_only":
        job.work_permit_required = True

    return job