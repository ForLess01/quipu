"""DOAJ articles API; only English and Spanish records are kept (docs/datasets/05)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any
from urllib.parse import quote

from app.connectors.base import Connector
from app.connectors.errors import SourceUnavailableError
from app.connectors.models import Language, RawDoc
from app.connectors.topics import Topic

ALLOWED_LANGS = ("en", "es")


class DoajConnector(Connector):
    name = "doaj"

    async def search(self, *, topic: Topic, languages: Sequence[Language], max_results: int) -> list[RawDoc]:
        docs: list[RawDoc] = []
        for lang in languages:
            url = f"https://doaj.org/api/search/articles/{quote(topic.query(lang), safe='')}"
            data = await self._get_json(url, {"pageSize": max_results})
            if not isinstance(data, dict):
                raise SourceUnavailableError("doaj: unexpected payload")
            for item in data.get("results") or []:
                doc = self._to_doc(item)
                if doc is not None:
                    docs.append(doc)
        return docs

    @staticmethod
    def _to_doc(item: Any) -> RawDoc | None:
        bib = item.get("bibjson") or {}
        langs = [str(x).lower() for x in (bib.get("journal") or {}).get("language", [])]
        lang = next((x for x in langs if x in ALLOWED_LANGS), None)
        if lang is None or not bib.get("title"):
            return None
        links = bib.get("link") or []
        return RawDoc(
            source="doaj",
            source_id=str(item.get("id", "")),
            lang=lang,  # type: ignore[arg-type]
            title=str(bib["title"]),
            text=str(bib.get("abstract") or ""),
            url=links[0].get("url") if links and isinstance(links[0], dict) else None,
        )
