import pytest

from core import ai, limits


@pytest.fixture(autouse=True)
def fresh_store(monkeypatch):
    store = limits._Store()
    monkeypatch.setattr(limits, "_store", lambda: store)
    return store


def test_per_visitor_limit_and_window_reset():
    t0 = 1_000_000.0
    for i in range(20):
        limits.consume("ai", visitor="v1", now=t0 + i)
    with pytest.raises(limits.LimitReached) as exc:
        limits.consume("ai", visitor="v1", now=t0 + 30)
    assert "20 AI requests per hour" in str(exc.value)
    # other visitors are unaffected
    limits.consume("ai", visitor="v2", now=t0 + 30)
    # an hour after the first request, a slot frees up
    limits.consume("ai", visitor="v1", now=t0 + 3600)


def test_global_cap(monkeypatch):
    monkeypatch.setattr(limits, "_setting",
                        lambda n: {"AI_LIMIT_PER_HOUR": 20, "AI_GLOBAL_PER_HOUR": 5, "NCBI_LIMIT_PER_HOUR": 60}[n])
    for i in range(5):
        limits.consume("ai", visitor=f"user{i}", now=100.0 + i)
    with pytest.raises(limits.LimitReached) as exc:
        limits.consume("ai", visitor="user99", now=110.0)
    assert "busy" in str(exc.value)


def test_ncbi_limit_separate_from_ai():
    for i in range(60):
        limits.consume("ncbi", visitor="v", now=500.0 + i)
    with pytest.raises(limits.LimitReached):
        limits.consume("ncbi", visitor="v", now=600.0)
    limits.consume("ai", visitor="v", now=600.0)  # AI budget untouched


def test_visitor_id_is_hashed():
    vid = limits.visitor_id()
    assert len(vid) == 16 and "." not in vid


def test_ask_reports_limit_as_friendly_error(monkeypatch):
    def over(kind, **kw):
        raise limits.LimitReached("You've reached the beta limit", 120)
    monkeypatch.setattr(limits, "consume", over)
    with pytest.raises(ai.AIUnavailable) as exc:
        ai.ask("hello")
    assert "beta limit" in str(exc.value)


def test_quota_errors_become_friendly(monkeypatch):
    monkeypatch.setattr(ai, "_secret", lambda n: {"OPENAI_COMPAT_API_KEY": "k",
                                                  "OPENAI_COMPAT_BASE_URL": "https://x"}.get(n))

    def boom(*a, **k):
        raise ai.AIUnavailable(ai.FRIENDLY_DOWN, "https://x returned 429: rate limit reached")
    monkeypatch.setattr(ai, "_openai_compatible", boom)
    with pytest.raises(ai.AIUnavailable) as exc:
        ai.ask("hello")
    assert str(exc.value) == ai.FRIENDLY_QUOTA and "429" in exc.value.details
