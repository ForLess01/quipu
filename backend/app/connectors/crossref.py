"""CrossRef works API: polite pool (`mailto`) and abstract-bearing records only (docs/datasets/05)."""

from __future__ import annotations

import re
from collections.abc import Sequence
from html import unescape

from app.connectors.base import Connector
from app.connectors.errors import SourceUnavailableError
from app.connectors.models import Language, RawDoc
from app.connectors.topics import Topic

_TAGS = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")


def strip_jats(abstract: str) -> str:
    return _WS.sub(" ", unescape(_TAGS.sub(" ", abstract))).strip()


class CrossrefConnector(Connector):
    name = "crossref"

    async def search(self, *, topic: Topic, languages: Sequence[Language], max_results: int) -> list[RawDoc]:
        docs: list[RawDoc] = []
        for lang in languages:
            data = await self._get_json(
                "https://api.crossref.org/works",
                {
                    "query": topic.query(lang),
                    "filter": "has-abstract:true",
                    "rows": max_results,
                    "mailto": self._contact,
                },
            )
            try:
                items = data["message"]["items"]
            except (KeyError, TypeError) as exc:
                raise SourceUnavailableError("crossref: unexpected payload") from exc
            for item in items:
                titles = item.get("title") or []
                abstract = strip_jats(item.get("abstract") or "")
                if not titles or not abstract:
                    continue
                item_lang = str(item.get("language") or lang)[:2].lower()
                if item_lang not in ("en", "es"):
                    continue
                docs.append(
                    RawDoc(
                        source="crossref",
                        source_id=str(item.get("DOI", "")),
                        lang=item_lang,  # type: ignore[arg-type]
                        title=str(titles[0]),
                        text=abstract,
                        url=item.get("URL"),
                    )
                )
        return docs
