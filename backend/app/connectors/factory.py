"""Wires the seven connectors with their per-source rate limiters."""

from __future__ import annotations

import httpx

from app.connectors.alicia import AliciaConnector
from app.connectors.arxiv import ArxivConnector
from app.connectors.base import Connector
from app.connectors.clock import Clock
from app.connectors.crossref import CrossrefConnector
from app.connectors.doaj import DoajConnector
from app.connectors.la_referencia import LaReferenciaConnector
from app.connectors.rate_limit import limiter_for
from app.connectors.wikipedia import WikibooksConnector, WikipediaConnector


def build_connectors(client: httpx.AsyncClient, clock: Clock, contact_email: str) -> dict[str, Connector]:
    classes = (
        WikipediaConnector,
        WikibooksConnector,
        ArxivConnector,
        AliciaConnector,
        LaReferenciaConnector,
        DoajConnector,
        CrossrefConnector,
    )
    return {c.name: c(client, limiter_for(c.name, clock), contact_email) for c in classes}
