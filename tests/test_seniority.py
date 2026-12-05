from jobagg.seniority import detect_seniority


def test_middle_detection():
    assert detect_seniority(title="Software Engineer II")[0] == "middle"
    assert detect_seniority(title="Mid-Level Backend Developer")[0] == "middle"
    assert detect_seniority(title="Regular Developer")[0] == "middle"


def test_junior_plus_and_senior():
    assert detect_seniority(title="Junior+ PHP Developer")[0] == "junior+"
    assert detect_seniority(title="Senior Laravel Engineer")[0] == "senior"


def test_missing_level():
    level, years = detect_seniority(title="Backend Developer")
    assert level is None
    assert years is None