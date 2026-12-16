"""Per-(topic, lang, source) JSON snapshots used when live and TTL data are missing."""

from __future__ import annotations

import json
import re
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from app.connectors.models import RawDoc

_SAFE = re.compile(r"^[a-z0-9_]+$")
_DOCS = TypeAdapter(list[RawDoc])


class SnapshotStore:
    """Reads `<dir>/<topic_id>__<lang>__<source>.json` containing a list of RawDoc objects."""

    def __init__(self, directory: Path) -> None:
        self._dir = Path(directory)

    def path_for(self, topic_id: str, lang: str, source: str) -> Path:
        for part in (topic_id, lang, source):
            if not _SAFE.match(part):
                raise ValueError("invalid snapshot key")
        return self._dir / f"{topic_id}__{lang}__{source}.json"

    def load(self, topic_id: str, lang: str, source: str) -> list[RawDoc] | None:
        path = self.path_for(topic_id, lang, source)
        if not path.is_file():
            return None
        try:
            return _DOCS.validate_python(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, ValidationError):
            return None

    def save(self, topic_id: str, lang: str, source: str, docs: list[RawDoc]) -> Path:
        """Atomically writes one snapshot file; every doc must match the file's language and source."""
        for doc in docs:
            if doc.lang != lang or doc.source != source:
                raise ValueError("snapshot docs must match the file's language and source")
        path = self.path_for(topic_id, lang, source)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(_DOCS.dump_python(docs, mode="json"), ensure_ascii=False, indent=1) + "\n"
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(payload, encoding="utf-8")
        tmp.replace(path)
        return path
