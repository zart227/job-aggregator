from jobagg.dedup import deduplicate_jobs


def test_soft_dedup_same_company_title_different_url():
    a = {
        "company": "Lemon.io",
        "title": "Senior React Developer",
        "employer_url": "https://lemon.io/jobs/1",
        "sources": ["himalayas"],
    }
    b = {
        "company": "Lemon.io",
        "title": "Senior React Developer",
        "employer_url": "https://lemon.io/jobs/1?utm=x",
        "sources": ["remoteok"],
    }
    merged = deduplicate_jobs([a, b])
    assert len(merged) == 1
    assert set(merged[0]["sources"]) == {"himalayas", "remoteok"}