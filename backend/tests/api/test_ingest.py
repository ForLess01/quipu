"""T-API-06 — POST /api/ingest/pdf, editorial ingestion (docs/06:147; docs/17:62)."""

from __future__ import annotations

import hashlib
import io
from collections.abc import Callable

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from tests.api.conftest import ADMIN_KEY

AUTH = {"X-Admin-Key": ADMIN_KEY}
TEXT = "Quipu keeps offline knowledge available for students in the Altiplano region today"


def make_pdf(text: str = TEXT, title: str | None = "Offline Knowledge") -> bytes:
    writer = PdfWriter()
    page = writer.add_blank_page(612, 792)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})}
    )
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 12 Tf 72 700 Td ({text}) Tj ET".encode() if text else b"")
    page[NameObject("/Contents")] = writer._add_object(stream)
    if title:
        writer.add_metadata({"/Title": title})
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def upload(client: TestClient, data: bytes, headers: dict[str, str] | None = None, name: str = "a.pdf"):
    return client.post(
        "/api/ingest/pdf", files={"file": (name, data, "application/pdf")}, headers=headers or {}
    )


def test_t_api_06_valid_pdf_returns_document_metadata(client: TestClient) -> None:
    data = make_pdf()
    response = upload(client, data, AUTH)
    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"doc_id", "title", "word_count", "bytes", "preview", "sha256"}
    assert payload["word_count"] == len(TEXT.split()) > 0
    assert payload["bytes"] == len(data)
    assert payload["sha256"] == hashlib.sha256(data).hexdigest()
    assert payload["title"] == "Offline Knowledge"
    assert payload["preview"].startswith("Quipu keeps offline")
    assert payload["doc_id"].startswith("pdf-")


def test_t_api_06_title_falls_back_to_first_line(client: TestClient) -> None:
    payload = upload(client, make_pdf(title=None), AUTH).json()
    assert payload["title"].startswith("Quipu keeps offline")


def test_t_api_06_file_over_10_mb_is_413(client: TestClient) -> None:
    data = make_pdf() + b"\0" * (10 * 1024 * 1024)
    assert upload(client, data, AUTH).status_code == 413


def test_t_api_06_file_of_exactly_10_mb_is_not_rejected_for_size(client: TestClient) -> None:
    pdf = make_pdf()
    data = pdf + b"\0" * (10 * 1024 * 1024 - len(pdf))
    assert len(data) == 10 * 1024 * 1024
    assert upload(client, data, AUTH).status_code == 200


def test_t_api_06_corrupt_or_non_pdf_is_400_without_trace(client: TestClient) -> None:
    for data in (b"not a pdf at all", b"%PDF-1.7\ngarbage that cannot be parsed", b""):
        response = upload(client, data, AUTH)
        assert response.status_code == 400, data
        assert "Traceback" not in response.text and "pypdf" not in response.text


def test_t_api_06_pdf_without_extractable_text_is_422(client: TestClient) -> None:
    response = upload(client, make_pdf(text=""), AUTH)
    assert response.status_code == 422


def test_t_api_06_without_authorization_nothing_is_ingested(client: TestClient) -> None:
    assert upload(client, make_pdf()).status_code == 401
    assert upload(client, make_pdf(), {"X-Admin-Key": "wrong-key"}).status_code == 403
    assert client.post("/api/ingest/pdf").status_code == 401  # auth runs before body validation


def test_t_api_06_missing_file_field_is_422(client: TestClient) -> None:
    assert client.post("/api/ingest/pdf", headers=AUTH).status_code == 422


def test_t_api_06_fails_closed_without_configured_key(make_app: Callable[..., FastAPI]) -> None:
    with TestClient(make_app(admin_key=None)) as client:
        assert upload(client, make_pdf(), AUTH).status_code == 403
