from datetime import datetime, timedelta, timezone

from jobagg.store import is_expired, is_fresh_publish


def _utc_naive_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def test_publish_freshness():
    recent = (_utc_naive_now() - timedelta(days=5)).isoformat()
    old = (_utc_naive_now() - timedelta(days=100)).isoformat()
    assert is_fresh_publish(recent, 45) is True
    assert is_fresh_publish(old, 45) is False


def test_expiry_in_past():
    past = (_utc_naive_now() - timedelta(days=1)).strftime("%Y-%m-%d")
    assert is_expired(past) is True