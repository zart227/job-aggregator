from __future__ import annotations

import random
import re
from collections import Counter
from typing import Any

from jobagg.config import load_config
from jobagg.description import job_stack_text
from jobagg.dedup import deduplicate_jobs
from jobagg.enrich import enrich_job
from jobagg.models import Job
from jobagg.score import score_job
from jobagg.sources.registry import build_collectors
from jobagg.store import JobStore, default_db_path, is_expired, is_fresh_publish
from jobagg.role_relevance import is_software_dev_role
from jobagg.tech import (
    low_weight_categories,
    match_all_categories,
    match_candidate_stack,
    match_technologies,
)


def filter_relevant(job: Job, config: dict[str, Any]) -> tuple[bool, str | None]:
    ok, reason = is_software_dev_role(job, config)
    if not ok:
        return False, reason
    text = job_stack_text(job)
    stacks, cat, _ = match_technologies(text, config)
    if not stacks:
        return False, "no_tech_in_body"
    overlap = match_candidate_stack(text, config)
    low = low_weight_categories(config)
    all_cats = match_all_categories(text, config)
    title = job.title or ""
    if not overlap and not low.intersection(all_cats):
        if stacks and (
            re.search(r"разработчик|программист", title, re.I)
            or re.search(r"fullstack", title, re.I)
        ):
            pass
        else:
            return False, "no_profile_stack_overlap"
    job.stack = stacks
    job.tech_category = cat
    return True, None


def run_collect(config_path: str | None = None, db_path: str | None = None) -> dict[str, Any]:
    config = load_config(config_path)
    store = JobStore(db_path or str(default_db_path(config)))
    freshness_days = int(config.get("digest", {}).get("freshness_days", 45))
    collectors = build_collectors(config)
    stats: dict[str, Any] = {
        "by_source": {},
        "errors": {},
        "fetched": 0,
        "stored": 0,
        "filtered_out": 0,
        "excluded_role_sample": [],
        "processing_errors": [],
    }
    excluded_titles: list[str] = []
    all_jobs: list[Job] = []
    try:
        for collector in collectors:
            jobs, err = collector.safe_collect()
            stats["by_source"][collector.name] = len(jobs)
            if err:
                stats["errors"][collector.name] = err
            all_jobs.extend(jobs)

        stats["fetched"] = len(all_jobs)
        dict_jobs = [j.to_dict() for j in all_jobs]
        deduped = deduplicate_jobs(dict_jobs)

        for d in deduped:
            job = Job.from_dict(d)
            if not is_fresh_publish(job.publish_date, freshness_days):
                stats["filtered_out"] += 1
                continue
            if is_expired(job.expiry_date):
                stats["filtered_out"] += 1
                continue
            rel, rel_reason = filter_relevant(job, config)
            if not rel:
                stats["filtered_out"] += 1
                if rel_reason and not rel_reason.startswith("no_tech"):
                    excluded_titles.append(job.title or "")
                continue
            try:
                enrich_job(job, config, restriction_list=job.location_restrictions)
                score_job(job, config)
                store.upsert_job(job)
                stats["stored"] += 1
            except Exception as exc:
                stats["processing_errors"].append(
                    f"{job.company}/{job.title[:40]}: {exc}"
                )
                stats["filtered_out"] += 1
        if excluded_titles:
            stats["excluded_role_sample"] = random.sample(
                excluded_titles, min(10, len(excluded_titles))
            )
    finally:
        store.close()
    return stats


def run_score(config_path: str | None = None, db_path: str | None = None) -> int:
    config = load_config(config_path)
    store = JobStore(db_path or str(default_db_path(config)))
    count = 0
    try:
        jobs = store.list_jobs()
        for job in jobs:
            enrich_job(job, config)
            score_job(job, config)
            store.upsert_job(job)
            count += 1
    finally:
        store.close()
    return count


def summarize_db(db_path: str | None = None) -> dict[str, Any]:
    store = JobStore(db_path or str(default_db_path()))
    try:
        jobs = store.list_jobs()
        geo = Counter(j.geo_class for j in jobs)
        top = sorted(jobs, key=lambda j: j.score or 0, reverse=True)[:10]
        return {
            "total": len(jobs),
            "geo": dict(geo),
            "top10": [
                {
                    "score": j.score,
                    "title": j.title,
                    "company": j.company,
                    "geo": j.geo_class,
                    "sources": j.sources,
                }
                for j in top
            ],
        }
    finally:
        store.close()