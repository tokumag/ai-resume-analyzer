"""File validation utilities for uploaded resume documents.

Ensures that files uploaded to the API adhere to size constraints,
supported MIME types, file extensions, and valid magic byte headers
for both PDF and image documents (PNG, JPEG, WEBP).
"""

from pathlib import Path

from resume_analyzer.core.exceptions import (
    EmptyDocumentError,
    FileParsingError,
    FileTooLargeError,
    UnsupportedFileTypeError,
)

# Supported extensions and MIME types
SUPPORTED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
SUPPORTED_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/webp",
}

# Magic bytes signatures
PDF_MAGIC_BYTES = b"%PDF-"
PNG_MAGIC_BYTES = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC_BYTES = b"\xff\xd8\xff"
WEBP_RIFF_BYTES = b"RIFF"
WEBP_HEADER_BYTES = b"WEBP"


def detect_document_mime_type(content: bytes, filename: str) -> str:
    """Detect and verify document MIME type based on extension and magic bytes.

    Args:
        content: Raw binary content of the file.
        filename: Name of the file.

    Returns:
        Verified MIME type string.

    Raises:
        FileParsingError: If magic bytes don't match the file format.
    """
    ext = Path(filename).suffix.lower()

    if ext == ".pdf":
        if PDF_MAGIC_BYTES not in content[:1024]:
            msg = f"File '{filename}' does not have a valid PDF header signature."
            raise FileParsingError(
                msg, detail="Missing %PDF- magic bytes signature in header."
            )
        return "application/pdf"

    if ext == ".png":
        if not content.startswith(PNG_MAGIC_BYTES):
            msg = f"File '{filename}' does not have a valid PNG image signature."
            raise FileParsingError(
                msg, detail="Missing PNG magic bytes header signature."
            )
        return "image/png"

    if ext in {".jpg", ".jpeg"}:
        if not content.startswith(JPEG_MAGIC_BYTES):
            msg = f"File '{filename}' does not have a valid JPEG image signature."
            raise FileParsingError(
                msg, detail="Missing JPEG magic bytes header signature."
            )
        return "image/jpeg"

    if ext == ".webp":
        if not (
            content.startswith(WEBP_RIFF_BYTES) and content[8:12] == WEBP_HEADER_BYTES
        ):
            msg = f"File '{filename}' does not have a valid WEBP image signature."
            raise FileParsingError(
                msg, detail="Missing WEBP RIFF/WEBP magic bytes signature."
            )
        return "image/webp"

    msg = f"Unsupported file extension '{ext}'."
    raise UnsupportedFileTypeError(msg)


def validate_document_file(
    content: bytes,
    filename: str,
    max_size_bytes: int,
) -> str:
    """Validate uploaded file bytes for PDF or Image compliance.

    Performs comprehensive validation:
    1. Empty file check
    2. Size limit check
    3. File extension check
    4. Magic bytes signature verification

    Args:
        content: Raw binary content of the file.
        filename: Name of the uploaded file.
        max_size_bytes: Maximum allowed file size in bytes.

    Returns:
        Verified MIME type string (e.g. 'application/pdf', 'image/png').

    Raises:
        EmptyDocumentError: If content is empty (0 bytes).
        FileTooLargeError: If content exceeds max_size_bytes.
        UnsupportedFileTypeError: If the file extension is not supported.
        FileParsingError: If magic bytes don't match the format.
    """
    if not content or len(content) == 0:
        msg = f"The uploaded file '{filename}' is empty."
        raise EmptyDocumentError(msg)

    if len(content) > max_size_bytes:
        size_mb = len(content) / (1024 * 1024)
        max_mb = max_size_bytes / (1024 * 1024)
        msg = f"File '{filename}' ({size_mb:.1f} MB) exceeds maximum allowed size of {max_mb:.1f} MB."
        raise FileTooLargeError(msg)

    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        msg = f"Unsupported file extension '{ext}'. Supported formats: {', '.join(sorted(SUPPORTED_EXTENSIONS))}."
        raise UnsupportedFileTypeError(msg)

    return detect_document_mime_type(content, filename)


def validate_pdf_file(
    content: bytes,
    filename: str,
    max_size_bytes: int,
) -> None:
    """Legacy helper for backward compatibility."""
    validate_document_file(content, filename, max_size_bytes)
