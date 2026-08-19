"""Unit tests for PDF file validation utility."""

import pytest

from resume_analyzer.core.exceptions import (
    EmptyDocumentError,
    FileParsingError,
    FileTooLargeError,
    UnsupportedFileTypeError,
)
from resume_analyzer.utils.file_validators import validate_pdf_file


def test_validate_valid_pdf() -> None:
    """Test that a valid PDF header passes validation."""
    valid_content = b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF"
    validate_pdf_file(
        content=valid_content,
        filename="resume.pdf",
        max_size_bytes=10 * 1024 * 1024,
    )


def test_validate_empty_content() -> None:
    """Test that 0-byte content raises EmptyDocumentError."""
    with pytest.raises(EmptyDocumentError) as exc_info:
        validate_pdf_file(content=b"", filename="resume.pdf", max_size_bytes=1024)
    assert "empty" in str(exc_info.value).lower()


def test_validate_file_too_large() -> None:
    """Test that content exceeding max_size_bytes raises FileTooLargeError."""
    large_content = b"%PDF-1.4 " + b"x" * 2000
    with pytest.raises(FileTooLargeError) as exc_info:
        validate_pdf_file(
            content=large_content, filename="large.pdf", max_size_bytes=1000
        )
    assert "exceeds maximum allowed size" in str(exc_info.value)


def test_validate_unsupported_extension() -> None:
    """Test that non-PDF extensions raise UnsupportedFileTypeError."""
    content = b"%PDF-1.7 mock content"
    with pytest.raises(UnsupportedFileTypeError) as exc_info:
        validate_pdf_file(
            content=content, filename="resume.docx", max_size_bytes=1024 * 1024
        )
    assert "Unsupported file extension" in str(exc_info.value)


def test_validate_invalid_magic_bytes() -> None:
    """Test that non-PDF files disguised with .pdf extension raise FileParsingError."""
    fake_pdf = b"GIF89a\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff\x00\x00\x00!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
    with pytest.raises(FileParsingError) as exc_info:
        validate_pdf_file(
            content=fake_pdf, filename="image.pdf", max_size_bytes=1024 * 1024
        )
    assert "valid PDF header signature" in str(exc_info.value)


def test_validate_valid_images() -> None:
    """Test that valid PNG, JPEG, and WEBP images pass validation."""
    from resume_analyzer.utils.file_validators import validate_document_file

    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    assert validate_document_file(png_bytes, "resume.png", 1024 * 1024) == "image/png"

    jpeg_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF"
    assert validate_document_file(jpeg_bytes, "resume.jpg", 1024 * 1024) == "image/jpeg"

    webp_bytes = b"RIFF\x00\x00\x00\x00WEBPVP8 "
    assert (
        validate_document_file(webp_bytes, "resume.webp", 1024 * 1024) == "image/webp"
    )


def test_validate_invalid_image_signatures() -> None:
    """Test that corrupted or invalid image signatures are rejected."""
    from resume_analyzer.utils.file_validators import validate_document_file

    with pytest.raises(FileParsingError) as exc:
        validate_document_file(b"NOT_A_PNG", "resume.png", 1024 * 1024)
    assert "valid PNG image signature" in str(exc.value)

    with pytest.raises(FileParsingError) as exc:
        validate_document_file(b"NOT_A_JPEG", "resume.jpg", 1024 * 1024)
    assert "valid JPEG image signature" in str(exc.value)

    with pytest.raises(FileParsingError) as exc:
        validate_document_file(b"NOT_A_WEBP", "resume.webp", 1024 * 1024)
    assert "valid WEBP image signature" in str(exc.value)
