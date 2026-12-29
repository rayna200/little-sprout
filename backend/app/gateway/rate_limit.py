from __future__ import annotations

import threading
import time
from collections import defaultdict


class LoginRateLimiter:
    """Process-local consecutive login failure limiter (P0 single-process demo)."""

    def __init__(self, max_failures: int = 5, window_seconds: int = 900) -> None:
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self._failures: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> list[float]:
        cutoff = now - self.window_seconds
        entries = [ts for ts in self._failures.get(key, []) if ts > cutoff]
        if entries:
            self._failures[key] = entries
        else:
            self._failures.pop(key, None)
        return entries

    def is_locked(self, key: str) -> bool:
        with self._lock:
            now = time.monotonic()
            entries = self._prune(key, now)
            return len(entries) >= self.max_failures

    def record_failure(self, key: str) -> None:
        with self._lock:
            now = time.monotonic()
            entries = self._prune(key, now)
            entries.append(now)
            self._failures[key] = entries

    def reset(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)


class GenerationRateLimiter:
    """Process-local per-teacher generation limiter."""

    def __init__(self, window_seconds: int = 30) -> None:
        self.window_seconds = window_seconds
        self._last: dict[str, float] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        if self.window_seconds <= 0:
            return True
        with self._lock:
            now = time.monotonic()
            last = self._last.get(key)
            if last is not None and now - last < self.window_seconds:
                return False
            self._last[key] = now
            return True


class ParentRateLimiter:
    """Process-local sliding-window limiter for anonymous parent public APIs."""

    def __init__(self, requests: int = 60, window_seconds: int = 60) -> None:
        self.requests = requests
        self.window_seconds = window_seconds
        self._events: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            entries = [ts for ts in self._events.get(key, []) if ts > cutoff]
            if len(entries) >= self.requests:
                self._events[key] = entries
                return False
            entries.append(now)
            self._events[key] = entries
            return True


class AdminWriteRateLimiter:
    """Process-local sliding-window limiter for admin resource writes."""

    def __init__(self, requests: int = 60, window_seconds: int = 60) -> None:
        self.requests = requests
        self.window_seconds = window_seconds
        self._events: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            entries = [ts for ts in self._events.get(key, []) if ts > cutoff]
            if len(entries) >= self.requests:
                self._events[key] = entries
                return False
            entries.append(now)
            self._events[key] = entries
            return True
