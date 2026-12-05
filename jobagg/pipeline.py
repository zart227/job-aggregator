from __future__ import annotations

from collections import Counter
from typing import Any

from jobagg.config import load_config
from jobagg.dedup import deduplicate_jobs
from jobagg.enrich import enrich_job
from jobagg.models import Job
from jobagg.score import score_job
from jobagg.sources.registry import build_collectors
from jobagg.store import JobStore, default_db_path, is_expired, is_fresh_publish
from jobagg.role_relevance import is_software_dev_role, role_match_text
from jobagg.tech import match_candidate_stack, match_technologies_in_role_text


def filter_relevant(job: Job, config: dict[str, Any]) -> bool:
    ok, _reason = is_software_dev_role(job, config)
    if not ok:
        return False
    stacks, cat, _ = match_technologies_in_role_text(job, config)
    if not stacks:
        return False
    overlap = match_candidate_stack(role_match_text(job), config)
    if not overlap:
        return False
    job.stack = stacks
    job.tech_category = cat
    return True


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
    }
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
            if not filter_relevant(job, config):
                stats["filtered_out"] += 1
                continue
            enrich_job(job, config, restriction_list=job.location_restrictions)
            score_job(job, config)
            store.upsert_job(job)
            stats["stored"] += 1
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