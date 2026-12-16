"""arXiv Atom API (abstracts) and HTML full text with abstract fallback (docs/datasets/05)."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from html import unescape

from app.connectors.base import Connector
from app.connectors.errors import SourceUnavailableError
from app.connectors.models import Language, RawDoc
from app.connectors.topics import Topic

ATOM = "{http://www.w3.org/2005/Atom}"
_TAGS = re.compile(r"<[^>]+>")
_BLOCKS = re.compile(r"<(script|style)\b.*?</\1>", re.S | re.I)
_WS = re.compile(r"\s+")


class ArxivConnector(Connector):
    name = "arxiv"
    languages = ("en",)

    async def search(self, *, topic: Topic, languages: Sequence[Language], max_results: int) -> list[RawDoc]:
        if "en" not in languages:
            return []
        response = await self._get_ok(
            "https://export.arxiv.org/api/query",
            {"search_query": f"all:{topic.query_en}", "start": 0, "max_results": max_results},
        )
        try:
            root = ET.fromstring(response.text)
        except ET.ParseError as exc:
            raise SourceUnavailableError("arxiv: invalid Atom") from exc
        docs: list[RawDoc] = []
        for entry in root.findall(f"{ATOM}entry"):
            url = (entry.findtext(f"{ATOM}id") or "").strip()
            title = _WS.sub(" ", entry.findtext(f"{ATOM}title") or "").strip()
            summary = _WS.sub(" ", entry.findtext(f"{ATOM}summary") or "").strip()
            if not url or not title:
                continue
            docs.append(
                RawDoc(
                    source="arxiv",
                    source_id=url.rsplit("/abs/", 1)[-1],
                    lang="en",
                    title=title,
                    text=summary,
                    url=url,
                )
            )
        return docs[:max_results]

    async def fetch_full_text(self, doc: RawDoc) -> str:
        """HTML full text; falls back to the abstract on 404 (not every paper has an HTML version)."""
        response = await self._get(f"https://arxiv.org/html/{doc.source_id}")
        if response.status_code == 404:
            return doc.text
        if response.status_code >= 400:
            raise SourceUnavailableError(f"arxiv: HTTP {response.status_code}")
        text = _TAGS.sub(" ", _BLOCKS.sub(" ", response.text))
        return _WS.sub(" ", unescape(text)).strip()
