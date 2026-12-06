"""PDFMerge API: upload 2+ PDFs and get one merged PDF back."""

import logging
import os

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import Response

from app.merge import InvalidPdfError, merge_pdfs, validate_pdf

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pdfmerge")

app = FastAPI(title="PDFMerge", version="0.1.0")

# Read limits from environment variables, with safe defaults.
# Later, Docker and Kubernetes change these without touching the code.
MAX_FILES = int(os.getenv("MAX_FILES", "10"))
MAX_FILE_MB = int(os.getenv("MAX_FILE_MB", "20"))
MAX_PAGES = int(os.getenv("MAX_PAGES", "500"))

@app.get("/health")
def health() -> dict:
    """Used by Docker/Kubernetes to check that the app is alive."""
    return {"status": "ok"}


@app.post("/merge")
async def merge(files: list[UploadFile] = File(..., description="2 or more PDFs, in merge order")):
    # 1. Check how many files were sent
    if len(files) < 2:
        raise HTTPException(status_code=400, detail="Upload at least 2 PDF files")
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"Upload at most {MAX_FILES} files")

    # 2. Read and validate each file
    max_bytes = MAX_FILE_MB * 1024 * 1024
    readers = []
    for upload in files:
        name = upload.filename or "file"
        data = await upload.read(max_bytes + 1)  # read 1 extra byte to detect "too big"
        if len(data) > max_bytes:
            raise HTTPException(status_code=413, detail=f"{name} is larger than {MAX_FILE_MB} MB")
        try:
            readers.append(validate_pdf(name, data, MAX_PAGES))
        except InvalidPdfError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # 3. Merge and return the PDF as a download
    merged, pages = merge_pdfs(readers)
    log.info("merged files=%d pages=%d bytes=%d", len(files), pages, len(merged))

    return Response(
        content=merged,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="merged.pdf"',
            "X-Total-Pages": str(pages),
        },
    )