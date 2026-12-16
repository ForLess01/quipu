"""Editorial PDF ingestion: parse an authorised PDF into document metadata (docs/06:147)."""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass

from pypdf import PdfReader

MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_PAGES = 500
PREVIEW_CHARS = 300
TITLE_CHARS = 120


class InvalidPdfError(Exception):
    """The bytes are not a readable PDF."""


class EmptyPdfError(Exception):
    """The PDF is valid but has no extractable text."""


@dataclass(frozen=True)
class IngestedPdf:
    doc_id: str
    title: str
    word_count: int
    bytes: int
    preview: str
    sha256: str


def ingest_pdf(data: bytes) -> IngestedPdf:
    if not data.lstrip(b"\x00 \t\r\n").startswith(b"%PDF-"):
        raise InvalidPdfError("missing PDF header")
    try:
        reader = PdfReader(io.BytesIO(data))
        if len(reader.pages) > MAX_PAGES:
            raise EmptyPdfError("too many pages")
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
        metadata_title = (reader.metadata.title if reader.metadata else None) or ""
    except (EmptyPdfError, InvalidPdfError):
        raise
    except Exception as exc:  # pypdf raises many types on malformed input
        raise InvalidPdfError("unreadable PDF") from exc
    words = text.split()
    if not words:
        raise EmptyPdfError("no extractable text")
    digest = hashlib.sha256(data).hexdigest()
    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    title = (metadata_title.strip() or first_line)[:TITLE_CHARS]
    return IngestedPdf(
        doc_id=f"pdf-{digest[:16]}",
        title=title,
        word_count=len(words),
        bytes=len(data),
        preview=" ".join(words)[:PREVIEW_CHARS],
        sha256=digest,
    )
