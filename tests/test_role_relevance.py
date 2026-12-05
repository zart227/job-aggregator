import json
from pathlib import Path

import pytest

from jobagg.models import Job
from jobagg.role_relevance import is_software_dev_role
from jobagg.score import score_job
from jobagg.tech import match_candidate_stack

FIXTURE = Path(__file__).parent / "fixtures" / "role_regression_cases.json"
CASES = json.loads(FIXTURE.read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_role_gate_cases(case):
    job = Job(
        company="Acme",
        title=case["title"],
        original_url="https://example.com/job",
        description_text=case.get("description_text", ""),
        key_requirements=case.get("key_requirements", ""),
    )
    ok, _ = is_software_dev_role(job)
    assert ok == case["expect_dev_role"]
    if case.get("expect_overlap") is True:
        assert match_candidate_stack(f"{job.title} {job.description_text}")
    if case.get("expect_overlap") is False:
        assert not match_candidate_stack(f"{job.title} {job.description_text}")


def test_java_only_low_tech_score():
    job = Job(
        company="Co",
        title="Java Backend Engineer",
        original_url="https://example.com/j",
        description_text="Java Spring Kubernetes microservices.",
        geo_class="worldwide",
        tech_category="other_backend",
        stack=["java"],
        level="middle",
        employment_type="contract",
    )
    scored = score_job(job)
    assert scored.score is not None
    assert "low_weight" in scored.fit_reason


def test_vedushiy_detected_senior():
    from jobagg.seniority import detect_seniority

    level, _ = detect_seniority("Ведущий Python-разработчик", "", "")
    assert level == "senior"


def test_laravel_dev_can_score_high():
    job = Job(
        company="Co",
        title="Remote Laravel Developer",
        original_url="https://example.com/j",
        description_text="PHP 8 Laravel Vue.js APIs.",
        geo_class="worldwide",
        employment_type="contract",
        level="middle",
    )
    scored = score_job(job)
    assert scored.score is not None
    assert scored.score > 40