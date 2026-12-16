"""Per-connector async rate limiters (AGENTS.md rule 6)."""

from __future__ import annotations

import asyncio

from app.connectors.clock import Clock

# Minimum seconds between request starts.
MIN_INTERVAL_S: dict[str, float] = {
    "arxiv": 3.0,  # 1 req / 3 s
    "crossref": 1 / 3,  # 3 req / s
    "doaj": 1 / 1.5,  # <= 1.5 req / s
    "alicia": 1.0,  # <= 1 req / s
    "la_referencia": 1.0,  # <= 1 req / s
    "wikipedia": 0.2,  # polite, no bursts (docs/datasets/03)
    "wikibooks": 0.2,
}


class RateLimiter:
    """Serialises request starts with a lock and enforces a minimum spacing."""

    def __init__(self, min_interval_s: float, clock: Clock) -> None:
        self._interval = min_interval_s
        self._clock = clock
        self._lock = asyncio.Lock()
        self._last: float | None = None

    async def acquire(self) -> None:
        async with self._lock:
            if self._last is not None:
                wait = self._last + self._interval - self._clock.now()
                if wait > 0:
                    await self._clock.sleep(wait)
            self._last = self._clock.now()


def limiter_for(source: str, clock: Clock) -> RateLimiter:
    return RateLimiter(MIN_INTERVAL_S[source], clock)
