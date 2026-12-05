from jobagg.models import Job
from jobagg.score import score_job


def test_emea_cap_69():
    job = Job(
        company="EU Co",
        title="Python Engineer II",
        original_url="https://example.com/x",
        geo_class="emea_europe",
        workable_from_vietnam=None,
        tech_category="python",
        stack=["python", "django"],
        level="middle",
        employment_type="contract",
        contractor_possible=True,
    )
    scored = score_job(job)
    assert scored.score is not None
    assert scored.score <= 69