import io
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError

class InvalidPdfError(ValueError):
    """Raised when an uploaded file is not a usable PDF."""


def validate_pdf(name: str, data: bytes, max_pages: int) -> PdfReader:
    """Check that `data` is a readable, unencrypted PDF and return a reader for it."""
    # 1. Every real PDF starts with "%PDF-". Cheap check before parsing.
    if not data.startswith(b"%PDF-"):
        raise InvalidPdfError(f"{name} is not a PDF file")

    # 2. Try to parse it. A damaged file raises PdfReadError.
    try:
        reader = PdfReader(io.BytesIO(data))
    except PdfReadError as exc:
        raise InvalidPdfError(f"{name} could not be read: {exc}") from exc

    # 3. Password-protected PDFs can't be merged without the password.
    if reader.is_encrypted:
        raise InvalidPdfError(f"{name} is password protected")

    # 4. Page limits protect the server from huge files.
    page_count = len(reader.pages)
    if page_count == 0:
        raise InvalidPdfError(f"{name} has no pages")
    if page_count > max_pages:
        raise InvalidPdfError(f"{name} has {page_count} pages (limit is {max_pages})")

    return reader


def merge_pdfs(readers: list[PdfReader]) -> tuple[bytes, int]:
    """Merge PDFs in the given order. Returns (merged_bytes, total_pages)."""
    writer = PdfWriter()
    for reader in readers:
        for page in reader.pages:
            writer.add_page(page)

    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue(), len(writer.pages)