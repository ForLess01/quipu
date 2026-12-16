"""Typed connector errors."""

from __future__ import annotations


class SourceUnavailableError(Exception):
    """A single source could not deliver (timeout, 403/Anubis, 5xx, malformed payload)."""


class NoDataAvailableError(Exception):
    """No live, TTL-cache or snapshot data exists for the request (maps to HTTP 503 later)."""

    def __init__(self, source_status: list[tuple[str, str]]) -> None:
        super().__init__("no live, ttl_cache or snapshot data available")
        self.source_status = source_status
