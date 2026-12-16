"""Fake clock and mock transport helpers. No test here ever touches the network or really sleeps."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import TypeVar

import httpx
import pytest

T = TypeVar("T")


class FakeClock:
    """Virtual time: sleeps advance instantly; `timeout` gives hanging work a short real grace period."""

    def __init__(self) -> None:
        self._now = 0.0

    def now(self) -> float:
        return self._now

    async def sleep(self, seconds: float) -> None:
        await asyncio.sleep(0)
        self._now += seconds

    async def timeout(self, awaitable: Awaitable[T], seconds: float) -> T:
        task = asyncio.ensure_future(awaitable)
        done, _ = await asyncio.wait({task}, timeout=0.05)
        if task in done:
            return task.result()
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        self._now += seconds
        raise TimeoutError


class Recorder:
    """MockTransport handler that records (virtual time, request) and delegates to routes."""

    def __init__(self, clock: FakeClock) -> None:
        self.clock = clock
        self.calls: list[tuple[float, httpx.Request]] = []
        self.routes: list[tuple[str, Callable[[httpx.Request], Awaitable[httpx.Response]]]] = []

    def route(self, host: str, handler: Callable[[httpx.Request], Awaitable[httpx.Response]]) -> None:
        self.routes.append((host, handler))

    def json_route(self, host: str, payload: object, status: int = 200) -> None:
        async def handler(_: httpx.Request) -> httpx.Response:
            return httpx.Response(status, json=payload)

        self.route(host, handler)

    def hang_route(self, host: str) -> None:
        async def handler(_: httpx.Request) -> httpx.Response:
            await asyncio.Event().wait()
            raise AssertionError("unreachable")

        self.route(host, handler)

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls.append((self.clock.now(), request))
        for host, handler in self.routes:
            if request.url.host == host:
                return await handler(request)
        return httpx.Response(404, text="no route")

    def to(self, host: str) -> list[tuple[float, httpx.Request]]:
        return [(t, r) for t, r in self.calls if r.url.host == host]

    def client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(self), timeout=5.0)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def net(clock: FakeClock) -> Recorder:
    return Recorder(clock)


ATOM_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2401.00001v1</id>
    <title>Frost
      prediction for quinoa</title>
    <summary>  An abstract
      about frost.  </summary>
  </entry>
</feed>"""

WIKI_SEARCH = {"query": {"search": [{"title": "Quinoa"}, {"title": "Altiplano"}]}}
WIKI_EXTRACTS = {
    "query": {
        "pages": {
            "1": {"title": "Quinoa", "extract": "Quinoa is a grain."},
            "2": {"title": "Altiplano", "extract": "The Altiplano is a plateau."},
        }
    }
}


def wiki_handler(request: httpx.Request) -> httpx.Response:
    if request.url.params.get("list") == "search":
        return httpx.Response(200, json=WIKI_SEARCH)
    return httpx.Response(200, json=WIKI_EXTRACTS)


def dump(payload: object) -> str:
    return json.dumps(payload)
