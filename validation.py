"""Pure-stdlib request/config validation (unit-testable without CrewAI)."""
import os
import time
from collections import defaultdict, deque

MAX_QUERY_LENGTH = 4000


def require_env(names):
    missing = [n for n in names if not os.getenv(n)]
    if missing:
        raise RuntimeError(
            "Missing required environment variables: " + ", ".join(missing)
            + ". Copy .env.example to .env and fill them in."
        )
    return {n: os.environ[n] for n in names}


def validate_query(payload):
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object with a 'query' field")
    query = payload.get("query")
    if not isinstance(query, str) or not query.strip():
        raise ValueError("'query' is required and must be a non-empty string")
    query = query.strip()
    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError(f"'query' must be at most {MAX_QUERY_LENGTH} characters")
    return query


class RateLimiter:
    """Simple in-memory sliding-window limiter (single-process only)."""

    def __init__(self, max_requests=30, window_seconds=60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits = defaultdict(deque)

    def allow(self, key, now=None):
        now = time.monotonic() if now is None else now
        hits = self._hits[key]
        while hits and now - hits[0] >= self.window_seconds:
            hits.popleft()
        if len(hits) >= self.max_requests:
            return False
        hits.append(now)
        return True
