from jobagg.salary import parse_salary


def test_salary_range_and_undisclosed():
    p = parse_salary("$80,000 - $100,000 per year gross")
    assert "80000" in p["display"].replace(",", "").lower() or "80" in p["display"]
    assert p["gross_net"] == "gross"

    u = parse_salary("")
    assert u["display"] == "Не раскрыта"