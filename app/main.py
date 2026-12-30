"""PDFMerge API: upload 2+ PDFs and get one merged PDF back."""

import asyncio
import logging
import os
import uuid

from pathlib import Path
from fastapi.responses import FileResponse
from datetime import datetime, timezone
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.exception_handlers import http_exception_handler
from app.merge import InvalidPdfError, merge_pdfs, validate_pdf
from app.storage import S3Storage

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pdfmerge")

class HideHealthyChecks(logging.Filter):
    """Drop successful /health lines so real errors are easy to see."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        return not ("GET /health " in message and message.endswith(" 200"))


logging.getLogger("uvicorn.access").addFilter(HideHealthyChecks())

app = FastAPI(title="PDFMerge", version="0.1.0")
STATIC_DIR = Path(__file__).parent / "static"


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """Serve the upload page."""
    return FileResponse(STATIC_DIR / "index.html")

# Read limits from environment variables, with safe defaults.
# Later, Docker and Kubernetes change these without touching the code.
MAX_FILES = int(os.getenv("MAX_FILES", "10"))
MAX_FILE_MB = int(os.getenv("MAX_FILE_MB", "20"))
MAX_PAGES = int(os.getenv("MAX_PAGES", "500"))

S3_BUCKET = os.getenv("S3_BUCKET", "pdfmerge-local")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL") or None  # empty = real AWS
S3_PUBLIC_ENDPOINT_URL = os.getenv("S3_PUBLIC_ENDPOINT_URL") or None  # address used in download links
URL_EXPIRY_SECONDS = int(os.getenv("URL_EXPIRY_SECONDS", "900"))

storage = S3Storage(S3_BUCKET, AWS_REGION, S3_ENDPOINT_URL, URL_EXPIRY_SECONDS, S3_PUBLIC_ENDPOINT_URL)

@app.exception_handler(HTTPException)
async def log_rejected_request(request: Request, exc: HTTPException):
    """Log why a request was rejected (400, 413). 502 is already logged with its traceback."""
    if exc.status_code < 500:
        log.warning("rejected path=%s status=%d reason=%r", request.url.path, exc.status_code, exc.detail)
    return await http_exception_handler(request, exc)

@app.get("/health")
def health() -> dict:
    """Used by Docker/Kubernetes to check that the app is alive."""
    return {"status": "ok"}


@app.post("/merge")
async def merge(files: list[UploadFile] = File(..., description="2 or more PDFs, in merge order")) -> dict:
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

    # 3. Merge
    merged, pages = await asyncio.to_thread(merge_pdfs, readers)

    # 4. Store in S3 under a unique, date-based key
    job_id = uuid.uuid4().hex
    day = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    key = f"merged/{day}/{job_id}.pdf"

    try:
        await asyncio.to_thread(storage.put_pdf, key, merged)
        url = storage.download_url(key, f"merged-{job_id[:8]}.pdf")
    except Exception:
        log.exception("S3 upload failed for job %s", job_id)
        raise HTTPException(status_code=502, detail="Could not store the merged PDF") from None

    log.info("job=%s files=%d pages=%d bytes=%d key=%s", job_id, len(files), pages, len(merged), key)
    return {
        "id": job_id,
        "pages": pages,
        "s3_key": key,
        "download_url": url,
        "expires_in_seconds": URL_EXPIRY_SECONDS,
    }

