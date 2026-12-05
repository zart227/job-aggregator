import json
from pathlib import Path

import pytest

from jobagg.exclusions import requires_security_clearance
from jobagg.geo import classify_geo
from jobagg.models import Job
from jobagg.score import score_job

FIXTURE = Path(__file__).parent / "fixtures" / "geo_regression_cases.json"


@pytest.fixture
def cases():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", json.loads(FIXTURE.read_text(encoding="utf-8")), ids=lambda c: c["id"])
def test_geo_regression_cases(case):
    geo, _detail, _vn = classify_geo(
        location_text=case.get("location_text", ""),
        restriction_list=case.get("restriction_list"),
        description=case.get("description", ""),
    )
    assert geo == case["expected_geo"]


def test_gdit_clearance_excluded_from_scoring():
    job = Job(
        company="GDIT",
        title="ServiceNow Developer",
        original_url="https://example.com/1",
        geo_class="us_only",
        description_text="Security clearance required. Secret clearance.",
        tech_category="python",
        stack=["python"],
        level="middle",
    )
    scored = score_job(job)
    assert scored.score == 0
    assert scored.score_bucket == "excluded"


def test_senior_title_capped():
    job = Job(
        company="BrowserStack",
        title="Senior SDE - Customer Engineering",
        original_url="https://example.com/2",
        geo_class="country_restricted",
        workable_from_vietnam=False,
        tech_category="python",
        stack=["python"],
        level="senior",
        employment_type="full_time",
    )
    scored = score_job(job)
    assert scored.score is not None
    assert scored.score <= 49