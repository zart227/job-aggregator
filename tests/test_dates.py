from datetime import datetime, timedelta

from jobagg.store import is_expired, is_fresh_publish


def test_publish_freshness():
    recent = (datetime.utcnow() - timedelta(days=5)).isoformat()
    old = (datetime.utcnow() - timedelta(days=100)).isoformat()
    assert is_fresh_publish(recent, 45) is True
    assert is_fresh_publish(old, 45) is False


def test_expiry_in_past():
    past = (datetime.utcnow() - timedelta(days=1)).strftime("%Y-%m-%d")
    assert is_expired(past) is True