"""Fair-use limits that protect BioNexus's free AI and NCBI allowances.

* Per visitor: a sliding one-hour window (default 20 AI requests, 60 NCBI requests).
* Whole app: a global hourly AI cap so one burst cannot exhaust the daily provider quota.

Visitors are identified by a one-way hash of their IP address (falling back to the browser
session), so no raw IP address is stored. Counters live only in server memory and reset on restart.
Limits can be changed in Streamlit secrets without code changes:
    AI_LIMIT_PER_HOUR, AI_GLOBAL_PER_HOUR, NCBI_LIMIT_PER_HOUR
"""
from __future__ import annotations

import hashlib
import threading
import time
import uuid
from collections import defaultdict, deque

WINDOW = 3600  # seconds
DEFAULTS = {"AI_LIMIT_PER_HOUR": 20, "AI_GLOBAL_PER_HOUR": 300, "NCBI_LIMIT_PER_HOUR": 60}


class LimitReached(RuntimeError):
    def __init__(self, message: str, retry_after: int):
        super().__init__(message)
        self.retry_after = retry_after


class _Store:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.hits: dict[str, deque] = defaultdict(deque)


_fallback_store = _Store()


def _store() -> _Store:
    try:
        import streamlit as st

        @st.cache_resource(show_spinner=False)
        def _shared() -> _Store:  # one store shared by all sessions of this app process
            return _Store()

        return _shared()
    except Exception:
        return _fallback_store


def _setting(name: str) -> int:
    try:
        import streamlit as st
        val = st.secrets.get(name)
        if val is not None:
            return int(val)
    except Exception:
        pass
    return DEFAULTS[name]


def visitor_id() -> str:
    """Stable, anonymised visitor key."""
    raw = None
    try:
        import streamlit as st
        fwd = st.context.headers.get("X-Forwarded-For") if st.context.headers else None
        raw = (fwd.split(",")[0].strip() if fwd else None) or st.context.ip_address
        if not raw:
            raw = st.session_state.setdefault("_bn_session", uuid.uuid4().hex)
    except Exception:
        raw = "local"
    return hashlib.sha256(f"bionexus:{raw}".encode()).hexdigest()[:16]


def _prune(q: deque, now: float) -> None:
    while q and now - q[0] >= WINDOW:
        q.popleft()


def _wait(q: deque, now: float) -> int:
    return max(60, int(WINDOW - (now - q[0])) + 1) if q else 60


def consume(kind: str, visitor: str | None = None, now: float | None = None) -> None:
    """Record one request of `kind` ("ai" or "ncbi"); raise LimitReached if over the limit."""
    now = time.time() if now is None else now
    visitor = visitor or visitor_id()
    store = _store()
    per_visitor = _setting("AI_LIMIT_PER_HOUR" if kind == "ai" else "NCBI_LIMIT_PER_HOUR")
    with store.lock:
        vq = store.hits[f"{kind}:{visitor}"]
        _prune(vq, now)
        if len(vq) >= per_visitor:
            mins = max(1, _wait(vq, now) // 60)
            label = "AI requests" if kind == "ai" else "database searches"
            raise LimitReached(
                f"You've reached the beta limit of {per_visitor} {label} per hour. "
                f"Please try again in about {mins} minute{'s' if mins != 1 else ''}. "
                "Computed analyses (DNA, protein, charts, reports) keep working.",
                _wait(vq, now),
            )
        if kind == "ai":
            gq = store.hits["ai:__global__"]
            _prune(gq, now)
            if len(gq) >= _setting("AI_GLOBAL_PER_HOUR"):
                mins = max(1, _wait(gq, now) // 60)
                raise LimitReached(
                    "BioNexus is very busy and its free AI allowance for this hour is used up. "
                    f"Please try again in about {mins} minutes — computed analyses still work.",
                    _wait(gq, now),
                )
            gq.append(now)
        vq.append(now)


def remaining(kind: str, visitor: str | None = None) -> int:
    now = time.time()
    visitor = visitor or visitor_id()
    store = _store()
    limit = _setting("AI_LIMIT_PER_HOUR" if kind == "ai" else "NCBI_LIMIT_PER_HOUR")
    with store.lock:
        q = store.hits[f"{kind}:{visitor}"]
        _prune(q, now)
        return max(0, limit - len(q))
