"""Shared HTTP plumbing for connectors: injectable client, limiter, polite headers, error mapping."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import httpx

from app.connectors.errors import SourceUnavailableError
from app.connectors.models import Language, RawDoc
from app.connectors.rate_limit import RateLimiter
from app.connectors.topics import Topic

REQUEST_TIMEOUT_S = 5.0
_BOT_WALL_MARKERS = ("anubis", "making sure you're not a bot", "just a moment")


def make_user_agent(contact_email: str) -> str:
    return f"Quipu/0.1 (+https://github.com/ForLess01/quipu; offline academic PWA; mailto:{contact_email})"


def make_client(transport: httpx.AsyncBaseTransport | None = None) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=transport, timeout=REQUEST_TIMEOUT_S, follow_redirects=True)


class Connector:
    """Base class. Subclasses implement `search` for a curated topic (never free text)."""

    name: str = ""
    languages: tuple[Language, ...] = ("en", "es")

    def __init__(self, client: httpx.AsyncClient, limiter: RateLimiter, contact_email: str) -> None:
        self._client = client
        self._limiter = limiter
        self._contact = contact_email
        self._user_agent = make_user_agent(contact_email)

    async def search(self, *, topic: Topic, languages: Sequence[Language], max_results: int) -> list[RawDoc]:
        raise NotImplementedError

    async def _get(self, url: str, params: Any = None) -> httpx.Response:
        await self._limiter.acquire()
        try:
            response = await self._client.get(
                url, params=params, headers={"User-Agent": self._user_agent, "Accept": "*/*"}
            )
        except httpx.HTTPError as exc:
            raise SourceUnavailableError(f"{self.name}: transport error") from exc
        return response

    async def _get_ok(self, url: str, params: Any = None) -> httpx.Response:
        """GET that treats every non-2xx (incl. Anubis/SciELO 403) and bot walls as unavailable."""
        response = await self._get(url, params)
        if response.status_code >= 400:
            raise SourceUnavailableError(f"{self.name}: HTTP {response.status_code}")
        head = response.text[:2000].lower()
        if any(marker in head for marker in _BOT_WALL_MARKERS):
            raise SourceUnavailableError(f"{self.name}: anti-bot challenge")
        return response

    async def _get_json(self, url: str, params: Any = None) -> Any:
        response = await self._get_ok(url, params)
        try:
            return response.json()
        except ValueError as exc:
            raise SourceUnavailableError(f"{self.name}: invalid JSON") from exc
