from jobagg.dedup import deduplicate_jobs


def test_cross_source_dedup_normalization():
    a = {
        "company": "Acme Inc.",
        "title": "Backend Developer",
        "employer_url": "https://jobs.lever.co/acme/backend-dev/",
        "sources": ["himalayas"],
        "source_ids": {"himalayas": "1"},
    }
    b = {
        "company": "ACME LLC",
        "title": "backend developer",
        "employer_url": "https://jobs.lever.co/acme/backend-dev",
        "sources": ["linkedin"],
        "source_ids": {"linkedin": "x"},
    }
    merged = deduplicate_jobs([a, b])
    assert len(merged) == 1
    assert set(merged[0]["sources"]) == {"himalayas", "linkedin"}