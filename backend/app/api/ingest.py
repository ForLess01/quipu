"""Editorial PDF ingestion route (docs/06:147, T-API-06). Admin key = editorial ACL."""

from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel

from app.api.deps import AdminDep
from app.services.ingest import MAX_PDF_BYTES, EmptyPdfError, InvalidPdfError, ingest_pdf

router = APIRouter(prefix="/api")

# Multipart framing adds a little overhead on top of the 10 MB file limit.
MAX_BODY_BYTES = MAX_PDF_BYTES + 64 * 1024


class IngestPdfResponse(BaseModel):
    doc_id: str
    title: str
    word_count: int
    bytes: int
    preview: str
    sha256: str


@router.post("/ingest/pdf", dependencies=[AdminDep], max_body_size=MAX_BODY_BYTES)
def ingest_pdf_route(file: UploadFile) -> IngestPdfResponse:
    data = file.file.read(MAX_PDF_BYTES + 1)
    if len(data) > MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="file_too_large")
    try:
        result = ingest_pdf(data)
    except InvalidPdfError:
        raise HTTPException(status_code=400, detail="invalid_pdf") from None
    except EmptyPdfError:
        raise HTTPException(status_code=422, detail="pdf_without_extractable_text") from None
    return IngestPdfResponse(**result.__dict__)
