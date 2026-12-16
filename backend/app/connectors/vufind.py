"""VuFind API v1 connectors: ALICIA-CONCYTEC and LA Referencia (docs/datasets/04)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from app.connectors.base import Connector
from app.connectors.errors import SourceUnavailableError
from app.connectors.models import Language, RawDoc
from app.connectors.topics import Topic

FIELDS = ["id", "title", "authors", "subjects", "urls", "summary", "languages"]


class VuFindConnector(Connector):
    endpoint = ""

    async def search(self, *, topic: Topic, languages: Sequence[Language], max_results: int) -> list[RawDoc]:
        docs: list[RawDoc] = []
        for lang in languages:
            params: list[tuple[str, Any]] = [("lookfor", topic.query(lang)), ("limit", max_results)]
            params += [("field[]", f) for f in FIELDS]
            data = await self._get_json(self.endpoint, params)
            if not isinstance(data, dict):
                raise SourceUnavailableError(f"{self.name}: unexpected payload")
            for rec in data.get("records") or []:
                doc = self._to_doc(rec, lang)
                if doc is not None:
                    docs.append(doc)
        return docs

    def _to_doc(self, rec: Any, lang: Language) -> RawDoc | None:
        if not isinstance(rec, dict) or not rec.get("id") or not rec.get("title"):
            return None
        summary = rec.get("summary") or ""
        if isinstance(summary, list):
            summary = " ".join(str(s) for s in summary)
        urls = rec.get("urls") or []
        url = urls[0].get("url") if urls and isinstance(urls[0], dict) else None
        return RawDoc(
            source=self.name,  # type: ignore[arg-type]
            source_id=str(rec["id"]),
            lang=lang,
            title=str(rec["title"]),
            text=str(summary),
            url=url,
        )


class AliciaConnector(VuFindConnector):
    name = "alicia"
    endpoint = "https://alicia.concytec.gob.pe/vufind/api/v1/search"


class LaReferenciaConnector(VuFindConnector):
    name = "la_referencia"
    endpoint = "https://www.lareferencia.info/vufind/api/v1/search"
