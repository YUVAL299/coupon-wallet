"""A small in-memory rate limiter, so one user cannot run up the LLM bill."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from collections.abc import Callable


class RateLimiter:
    def __init__(
        self,
        max_events: int,
        per_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max = max_events
        self._window = per_seconds
        self._clock = clock
        self._events: defaultdict[object, deque[float]] = defaultdict(deque)

    def allow(self, key: object) -> bool:
        """Record an event for ``key`` and return False if it is over the limit."""
        now = self._clock()
        events = self._events[key]
        while events and now - events[0] >= self._window:
            events.popleft()
        if len(events) >= self._max:
            return False
        events.append(now)
        return True
