"""Wikipedia and Wikibooks via the MediaWiki Action API (docs/datasets/03)."""

from __future__ import annotations

from collections.abc import Sequence

from app.connectors.base import Connector
from app.connectors.errors import SourceUnavailableError
from app.connectors.models import Language, RawDoc
from app.connectors.topics import Topic

EXTRACT_BATCH = 20  # MediaWiki caps exlimit=max at 20 extracts per request


class MediaWikiConnector(Connector):
    host_suffix = "wikipedia.org"

    async def search(self, *, topic: Topic, languages: Sequence[Language], max_results: int) -> list[RawDoc]:
        docs: list[RawDoc] = []
        for lang in languages:
            docs.extend(await self._search_lang(topic.query(lang), lang, max_results))
        return docs

    async def _search_lang(self, query: str, lang: Language, limit: int) -> list[RawDoc]:
        api = f"https://{lang}.{self.host_suffix}/w/api.php"
        data = await self._get_json(
            api,
            {
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": limit,
                "format": "json",
            },
        )
        try:
            titles = [hit["title"] for hit in data["query"]["search"]][:limit]
        except (KeyError, TypeError) as exc:
            raise SourceUnavailableError(f"{self.name}: unexpected payload") from exc
        docs: list[RawDoc] = []
        for i in range(0, len(titles), EXTRACT_BATCH):
            batch = titles[i : i + EXTRACT_BATCH]
            extracts = await self._extracts(api, batch)
            for title in batch:
                docs.append(
                    RawDoc(
                        source=self.name,  # type: ignore[arg-type]
                        source_id=title,
                        lang=lang,
                        title=title,
                        text=extracts.get(title, ""),
                        url=f"https://{lang}.{self.host_suffix}/wiki/{title.replace(' ', '_')}",
                    )
                )
        return docs

    async def _extracts(self, api: str, titles: list[str]) -> dict[str, str]:
        data = await self._get_json(
            api,
            {
                "action": "query",
                "prop": "extracts",
                "exintro": 1,
                "exlimit": "max",
                "explaintext": 1,
                "titles": "|".join(titles),
                "format": "json",
            },
        )
        try:
            pages = data["query"]["pages"].values()
            return {p["title"]: p.get("extract", "") or "" for p in pages}
        except (KeyError, TypeError, AttributeError) as exc:
            raise SourceUnavailableError(f"{self.name}: unexpected payload") from exc


class WikipediaConnector(MediaWikiConnector):
    name = "wikipedia"
    host_suffix = "wikipedia.org"


class WikibooksConnector(MediaWikiConnector):
    name = "wikibooks"
    host_suffix = "wikibooks.org"
