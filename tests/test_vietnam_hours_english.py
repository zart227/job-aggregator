from jobagg.english import detect_english_requirement
from jobagg.geo import workable_from_vietnam
from jobagg.hours import detect_hours


def test_vietnam_availability():
    assert workable_from_vietnam("worldwide", False) is True
    assert workable_from_vietnam("us_only", False) is False
    assert workable_from_vietnam("country_restricted", False) is False


def test_hours_detection():
    assert detect_hours("Part-time role, 20 hours per week") == "20 h/week"
    assert detect_hours("10-15 hours/week contract") == "10-15 h/week"


def test_english_fluent_penalty_signal():
    assert detect_english_requirement("Fluent English required") == "fluent/native/C1+"