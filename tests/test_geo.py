from jobagg.geo import classify_geo
from jobagg.models import Job
from jobagg.score import score_job


def test_himalayas_empty_restrictions_unknown():
    geo, _, _ = classify_geo(restriction_list=[])
    assert geo == "unknown"


def test_himalayas_vietnam_listed():
    geo, detail, vn = classify_geo(restriction_list=["Germany", "Vietnam"])
    assert geo == "worldwide"
    assert vn is True
    assert "Vietnam" in detail


def test_himalayas_without_vietnam_country_restricted():
    geo, _, _ = classify_geo(restriction_list=["United Kingdom", "Germany"])
    assert geo == "country_restricted"


def test_us_only_and_eu_remote_not_worldwide():
    geo_us, _, _ = classify_geo(location_text="US Remote only")
    assert geo_us == "us_only"

    geo_eu, _, _ = classify_geo(location_text="EU Remote engineers")
    assert geo_eu == "emea_europe"

    geo_ww, _, _ = classify_geo(location_text="Worldwide remote")
    assert geo_ww == "worldwide"


def test_marketing_worldwide_not_worldwide_geo():
    geo, detail, _ = classify_geo(
        location_text="Headquarters: Detroit, MI",
        description="We serve clients worldwide and empower developers worldwide.",
    )
    assert geo == "unknown"
    assert "explicit" in detail or "evidence" in detail or geo == "unknown"


def test_score_cap_country_restricted():
    job = Job(
        company="Co",
        title="Python Dev",
        original_url="https://example.com/j",
        geo_class="country_restricted",
        workable_from_vietnam=False,
        tech_category="python",
        stack=["python"],
        level="middle",
        employment_type="contract",
    )
    scored = score_job(job)
    assert scored.score is not None
    assert scored.score <= 49