import json
from pathlib import Path

from jobagg.eligibility import (
    is_apply_candidate,
    is_junior_entry_job,
    is_top_middle_list_job,
    passes_role_gate,
)
from jobagg.geo import classify_arbeitnow_geo, classify_geo
from jobagg.liveness import check_jobs_liveness
from jobagg.models import Job
from jobagg.pipeline import filter_relevant
from jobagg.sources.getmatch import GetmatchCollector
from jobagg.store import JobStore
from jobagg.config import load_config

FIXTURE = Path(__file__).parent / "fixtures" / "getmatch_offer_sample.json"


def test_getmatch_maps_company_dict_and_absolute_url():
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    coll = GetmatchCollector(load_config())
    job = coll._map_offer(raw, "abc-123")
    assert job.company == "Acme RU"
    assert job.employer_url.startswith("https://getmatch.ru/vacancies/")
    assert "Django" in job.description_text
    assert job.salary != "Не раскрыта"
    assert "Москва" in (job.remote_geography or "")
    assert job.source_remote is True


def test_arbeitnow_munich_not_worldwide():
    geo, detail, _ = classify_geo(
        location_text="Munich, Germany",
        sources=["arbeitnow"],
        source_remote=True,
    )
    assert geo != "worldwide"
    assert geo in ("country_restricted", "emea_europe")


def test_arbeitnow_non_remote_classified_restricted():
    result = classify_arbeitnow_geo("London", False)
    assert result is not None
    assert result[0] == "country_restricted"


def test_junior_excluded_from_top_middle_and_apply():
    config = load_config()
    job = Job(
        company="Co",
        title="Junior Python Developer",
        original_url="https://example.com/j",
        geo_class="worldwide",
        score=85,
        level="junior",
        source_type="job_board",
        stack=["python"],
        tech_category="python",
        description_text="Python Django backend developer",
    )
    assert is_junior_entry_job(job, config)
    assert not is_top_middle_list_job(job, config)
    assert not is_apply_candidate(job, config)


def test_russian_fullstack_title_passes_role_gate_and_filter():
    config = load_config()
    job = Job(
        company="Co",
        title="Fullstack-разработчик",
        original_url="https://example.com/fs",
        description_text="Ищем разработчика на PHP и Laravel",
        key_requirements="PHP, Laravel",
    )
    assert passes_role_gate(job, config)
    ok, reason = filter_relevant(job, config)
    assert ok, reason


def test_implementation_consultant_fails_role_gate():
    config = load_config()
    job = Job(
        company="Co",
        title="Implementation Consultant",
        original_url="https://example.com/ic",
        description_text="Python Django API",
    )
    assert not passes_role_gate(job, config)


def test_check_live_targets_apply_candidates_only(tmp_path):
    config = load_config()
    db = tmp_path / "jobs.db"
    store = JobStore(db)
    high = Job(
        company="Good",
        title="Python Developer",
        original_url="https://example.com/g",
        geo_class="worldwide",
        score=80,
        level="middle",
        source_type="job_board",
        stack=["python"],
        tech_category="python",
        description_text="Python developer Django",
    )
    low = Job(
        company="Low",
        title="Python Developer",
        original_url="https://example.com/l",
        geo_class="worldwide",
        score=40,
        level="middle",
        source_type="job_board",
    )
    store.upsert_job(high)
    store.upsert_job(low)
    stats = check_jobs_liveness(store, limit=None, apply_candidates_only=True, config_path=None)
    assert stats["targets"] == 1
    store.close()