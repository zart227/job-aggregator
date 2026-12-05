from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from jobagg.config import load_config
from jobagg.eligibility import (
    is_apply_candidate,
    is_senior_job,
    is_top_middle_list_job,
    passes_role_gate,
)
from jobagg.models import Job
from jobagg.store import JobStore, default_db_path
from jobagg.timeutil import utc_now, utc_now_iso


def _job_line(j: Job) -> str:
    url = j.employer_url or j.original_url
    return (
        f"- **{j.score}** {j.title} @ {j.company} "
        f"({j.geo_class}, {j.employment_type or 'n/a'}) — {url}"
    )


def _is_job_board(j: Job) -> bool:
    return (j.source_type or "job_board") != "talent_marketplace"


def _sort_for_main_lists(jobs: list[Job]) -> list[Job]:
    """Middle/non-senior first, then by score descending."""
    return sorted(
        jobs,
        key=lambda j: (is_senior_job(j), -(j.score or 0)),
    )


def build_digest_sections(jobs: list[Job], config: dict[str, Any]) -> dict[str, list[Job]]:
    digest_cfg = config.get("digest", {})
    top_n = int(digest_cfg.get("top_middle_count", 10))

    board_jobs = [j for j in jobs if _is_job_board(j)]
    marketplace_jobs = [j for j in jobs if not _is_job_board(j)]

    live_jobs = [
        j
        for j in board_jobs
        if j.is_live is not False and j.score is not None and j.score_bucket != "excluded"
    ]
    live_jobs = _sort_for_main_lists(live_jobs)

    top_middle = [j for j in live_jobs if is_top_middle_list_job(j, config)][:top_n]

    part_time = [
        j
        for j in live_jobs
        if passes_role_gate(j, config)
        and (
            j.employment_type in ("part_time", "contract", "freelance", "b2b", "hourly")
            or (j.hours_per_week and "part" in j.hours_per_week.lower())
        )
    ][:top_n]

    worldwide = [
        j for j in live_jobs if j.geo_class in ("worldwide", "international_contractor")
    ][:top_n]

    unknown_geo = [
        j for j in live_jobs if j.geo_class == "unknown" and (j.score or 0) >= 50
    ][:top_n]

    talent_marketplace = _sort_for_main_lists(
        [
            j
            for j in marketplace_jobs
            if j.is_live is not False and j.score is not None and j.score_bucket != "excluded"
        ]
    )[:top_n]

    contractor_companies: list[tuple[str, int]] = []
    counter: Counter[str] = Counter()
    for j in board_jobs:
        if j.geo_class in ("worldwide", "international_contractor") or j.contractor_possible:
            counter[j.company] += 1
    contractor_companies = counter.most_common(15)

    return {
        "top_middle": top_middle,
        "part_time_contract": part_time,
        "worldwide": worldwide,
        "promising_unknown_geo": unknown_geo,
        "talent_marketplace": talent_marketplace,
        "_contractor_company_counts": contractor_companies,
    }


def render_markdown(sections: dict[str, Any], generated_at: str) -> str:
    lines = [f"# Job digest\n\nGenerated: {generated_at}\n"]
    mapping = [
        ("top_middle", "Top Middle / Mid-level (job boards)"),
        ("part_time_contract", "Part-time / contract / B2B"),
        ("worldwide", "Worldwide / international contractor"),
        ("promising_unknown_geo", "Promising unknown geography"),
        ("talent_marketplace", "Talent marketplaces (vetting — not in apply list)"),
    ]
    for key, title in mapping:
        items = sections.get(key, [])
        lines.append(f"\n## {title}\n")
        if not items:
            lines.append("_No matches._\n")
            continue
        for j in items:
            lines.append(_job_line(j))
        lines.append("")

    lines.append("\n## Companies regularly hiring international contractors\n")
    for company, count in sections.get("_contractor_company_counts", [])[:10]:
        lines.append(f"- {company} ({count} listings in DB)")
    lines.append("")
    return "\n".join(lines)


def apply_candidates_json(jobs: list[Job], config: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for j in jobs:
        if not is_apply_candidate(j, config):
            continue
        out.append(
            {
                "company": j.company,
                "title": j.title,
                "url": j.employer_url or j.original_url,
                "score": j.score,
                "geo_class": j.geo_class,
                "employment_type": j.employment_type,
                "hours_per_week": j.hours_per_week,
                "fit_reason": j.fit_reason,
                "sources": j.sources,
                "source_type": j.source_type,
            }
        )
    return out


def write_digest(
    output_dir: str | Path,
    store: JobStore,
    config: dict[str, Any] | None = None,
) -> dict[str, Path]:
    config = config or load_config()
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = store.list_jobs()
    sections = build_digest_sections(jobs, config)
    ts = utc_now().strftime("%Y-%m-%d")
    md_path = out_dir / f"digest-{ts}.md"
    json_path = out_dir / f"digest-{ts}.json"
    apply_path = out_dir / f"apply-candidates-{ts}.json"

    serializable = {
        k: [j.to_dict() for j in v] if isinstance(v, list) and v and isinstance(v[0], Job) else v
        for k, v in sections.items()
    }
    md_path.write_text(render_markdown(sections, utc_now_iso()), encoding="utf-8")
    json_path.write_text(json.dumps(serializable, ensure_ascii=False, indent=2), encoding="utf-8")
    apply_path.write_text(
        json.dumps(apply_candidates_json(jobs, config), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return {"markdown": md_path, "json": json_path, "apply": apply_path}


def run_digest(
    output_dir: str = "data/digests",
    db_path: str | None = None,
    config_path: str | None = None,
) -> dict[str, Path]:
    config = load_config(config_path)
    path = db_path or str(default_db_path(config))
    store = JobStore(path)
    try:
        return write_digest(output_dir, store, config)
    finally:
        store.close()