from __future__ import annotations

from typing import Any

from jobagg.config import load_config
from jobagg.exclusions import requires_security_clearance
from jobagg.models import Job
from jobagg.description import job_stack_text
from jobagg.role_relevance import is_software_dev_role
from jobagg.seniority import detect_seniority
from jobagg.tech import (
    low_weight_categories,
    match_all_categories,
    match_candidate_stack,
    match_technologies_in_role_text,
)

BUCKETS = [
    (85, "excellent"),
    (70, "apply"),
    (50, "possible"),
    (0, "low"),
]


def score_bucket(total: int) -> str:
    for threshold, name in BUCKETS:
        if total >= threshold:
            return name
    return "low"


def score_job(job: Job, config: dict[str, Any] | None = None) -> Job:
    config = config or load_config()
    caps = config.get("location_restrictions", {}).get("geo_score_caps", {})
    profile = config.get("profile", {})
    salary_cfg = config.get("salary_preferences", {})
    emp_cfg = config.get("employment_types", {})
    seniority_cfg = config.get("seniority_levels", {})
    undisclosed = salary_cfg.get("undisclosed_label", "Не раскрыта")

    reasons: list[str] = []
    text = " ".join(
        filter(
            None,
            [job.title, job.description_text, job.key_requirements, job.responsibilities],
        )
    )

    if requires_security_clearance(text):
        job.score = 0
        job.score_bucket = "excluded"
        job.fit_reason = "excluded:security_clearance"
        return job

    dev_ok, dev_reason = is_software_dev_role(job, config)
    if not dev_ok:
        job.score = 0
        job.score_bucket = "excluded"
        job.fit_reason = f"excluded:non_dev_role ({dev_reason})"
        return job

    role_text = job_stack_text(job)
    stack_overlap = match_candidate_stack(role_text, config)
    stacks, cat, _ = match_technologies_in_role_text(job, config)
    if stacks:
        job.stack = stacks
    if cat:
        job.tech_category = cat

    # Technology 30 — requires candidate stack overlap in title/requirements
    tech_score = 0.0
    cats = config.get("technology_categories") or {}
    cat = job.tech_category or ""
    no_overlap_cap = int(config.get("role_filter", {}).get("no_stack_overlap_score_cap", 40))

    low_cats = low_weight_categories(config)
    all_cats = match_all_categories(role_text, config)
    if not stack_overlap and low_cats.intersection(all_cats):
        cat = "other_backend" if "other_backend" in all_cats else sorted(low_cats.intersection(all_cats))[0]
    if not stack_overlap and cat in low_cats:
        tech_score = 30 * float(cats.get(cat, {}).get("weight", 0.35))
        reasons.append(f"tech:{cat}_low_weight={tech_score:.0f}")
    elif not stack_overlap:
        reasons.append("tech:no_stack_overlap=0")
    elif cat and cats.get(cat, {}).get("enabled", True):
        tech_score = 30 * float(cats[cat].get("weight", 0.5))
        tech_score = min(30, tech_score + min(3, len(stack_overlap)))
        reasons.append(f"tech:{cat}+overlap={tech_score:.0f}")
    elif stacks:
        tech_score = min(20, 10 + 3 * len(stack_overlap))
        reasons.append(f"tech:partial_overlap={tech_score:.0f}")
    else:
        reasons.append("tech:none=0")

    # Level 20
    level_score = 10
    level = (job.level or "").lower()
    if not level:
        detected, _ = detect_seniority(job.title or "", "", text)
        level = (detected or "").lower()
    targets = [t.lower() for t in seniority_cfg.get("target", [])]
    if level in targets or level.replace(" ", "") in [t.replace(" ", "") for t in targets]:
        level_score = 20
        reasons.append("level:target=20")
    elif level in ("junior+", "junior"):
        level_score = 14 if level == "junior+" else 8
        reasons.append(f"level:{level}={level_score}")
    elif level == "senior":
        level_score = 3
        reasons.append("level:senior=3")
    elif level is None or level == "":
        level_score = 15
        reasons.append("level:untitled=15")
    else:
        level_score = 12
        reasons.append(f"level:{level}=12")

    # Vietnam 20
    vn_score = 0
    geo = job.geo_class
    if job.workable_from_vietnam is True or job.vietnam_listed:
        vn_score = 20
        reasons.append("vietnam:yes=20")
    elif geo in ("worldwide", "international_contractor"):
        vn_score = 18
        reasons.append(f"vietnam:likely_{geo}=18")
    elif geo == "emea_europe":
        vn_score = 8
        reasons.append("vietnam:emea_check=8")
    elif geo == "unknown":
        vn_score = 10
        reasons.append("vietnam:unknown=10")
    else:
        vn_score = 0
        reasons.append(f"vietnam:no_{geo}=0")

    # Employment 15
    emp_score = 0
    et = job.employment_type or ""
    et_key = et.replace("-", "_")
    if et_key in emp_cfg and emp_cfg[et_key].get("enabled", True):
        emp_score = 15 * float(emp_cfg[et_key].get("weight", 0.7))
    elif et:
        emp_score = 8
    hrs = job.hours_per_week or ""
    pref_min = profile.get("hours_preferred_min", 10)
    pref_max = profile.get("hours_preferred_max", 25)
    if "part" in hrs.lower() or any(x in (hrs or "") for x in ("10", "15", "20", "25")):
        emp_score = min(15, emp_score + 3)
    reasons.append(f"employment={emp_score:.0f}")

    # English 10 (profile A2-B1)
    eng = (job.english_requirement or "").lower()
    eng_score = 8
    if "fluent" in eng or "native" in eng or "c1" in eng:
        eng_score = 2
        reasons.append("english:high_req=2")
    elif eng:
        eng_score = 7
        reasons.append("english:ok=7")
    else:
        reasons.append("english:default=8")

    # Salary 5
    sal_score = 2
    if job.salary and job.salary != undisclosed:
        sal_score = 5
        reasons.append("salary:disclosed=5")
    else:
        reasons.append("salary:undisclosed=2")

    total = int(round(tech_score + level_score + vn_score + emp_score + eng_score + sal_score))

    cap = None
    if geo in ("us_only", "country_restricted"):
        cap = int(caps.get("us_only" if geo == "us_only" else "country_restricted", 49))
    elif geo in ("emea_europe", "unknown"):
        cap = int(caps.get("emea_europe" if geo == "emea_europe" else "unknown", 69))
    if cap is not None and total > cap:
        reasons.append(f"cap:{geo}->{cap}")
        total = cap

    senior_cap = int((config.get("seniority_levels") or {}).get("senior_score_cap", 60))
    if level == "senior" and total > senior_cap:
        reasons.append(f"cap:senior->{senior_cap}")
        total = senior_cap

    if not stack_overlap and cat not in low_cats and total > no_overlap_cap:
        reasons.append(f"cap:no_stack_overlap->{no_overlap_cap}")
        total = no_overlap_cap

    job.score = total
    job.score_bucket = score_bucket(total)
    job.fit_reason = "; ".join(reasons)
    return job