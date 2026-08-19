"""Unit tests for PDF Parser Service."""

from pathlib import Path
from unittest.mock import patch

import pytest

from resume_analyzer.core.config import Settings
from resume_analyzer.core.exceptions import (
    EmptyDocumentError,
    FileParsingError,
)
from resume_analyzer.services.parser import PDFParserService
from tests.fixtures.sample_resumes import SAMPLE_RESUME_TEXT, create_mock_pdf_bytes


def test_parse_valid_pdf_bytes(test_settings: Settings) -> None:
    """Test extracting structured content from a valid PDF byte stream."""
    parser = PDFParserService(settings=test_settings)
    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)

    parsed = parser.parse_bytes(content=pdf_bytes, filename="alex_mercer.pdf")

    # Verify metadata
    assert parsed.metadata.filename == "alex_mercer.pdf"
    assert parsed.metadata.page_count >= 1
    assert parsed.metadata.has_text_layer is True
    assert parsed.metadata.word_count > 50

    # Verify contact extraction
    assert parsed.contact_info.email == "alex.mercer@example.com"
    assert parsed.contact_info.phone is not None
    assert "linkedin.com/in/alexmercer" in (parsed.contact_info.linkedin_url or "")
    assert "github.com/alexmercer" in (parsed.contact_info.github_url or "")
    assert parsed.contact_info.name == "Alex Mercer"

    # Verify sections detection
    assert "Experience" in parsed.detected_sections
    assert "Education" in parsed.detected_sections
    assert "Skills" in parsed.detected_sections

    # Verify skills parsed
    assert len(parsed.skills) > 0
    all_extracted_skills = [s for cat in parsed.skills for s in cat.skills]
    assert any("Python" in s for s in all_extracted_skills)
    assert any("FastAPI" in s for s in all_extracted_skills)


def test_parse_empty_text_pdf(test_settings: Settings) -> None:
    """Test that a PDF without any readable text layer raises EmptyDocumentError."""
    parser = PDFParserService(settings=test_settings)
    # Create empty PDF without text
    empty_pdf = create_mock_pdf_bytes(text="   ")

    with pytest.raises(EmptyDocumentError) as exc_info:
        parser.parse_bytes(content=empty_pdf, filename="empty.pdf")
    assert (
        "No machine-readable text" in str(exc_info.value)
        or "empty" in str(exc_info.value).lower()
    )


def test_parse_from_file_path(tmp_path: Path, test_settings: Settings) -> None:
    """Test reading and parsing a PDF directly from the filesystem."""
    parser = PDFParserService(settings=test_settings)
    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)
    pdf_path = tmp_path / "resume_disk.pdf"
    pdf_path.write_bytes(pdf_bytes)

    parsed = parser.parse_file(pdf_path)
    assert parsed.metadata.filename == "resume_disk.pdf"
    assert parsed.contact_info.email == "alex.mercer@example.com"


def test_parse_non_existent_file(test_settings: Settings) -> None:
    """Test that attempting to parse a non-existent file path raises FileParsingError."""
    parser = PDFParserService(settings=test_settings)
    with pytest.raises(FileParsingError) as exc_info:
        parser.parse_file("does_not_exist_12345.pdf")
    assert "File not found" in str(exc_info.value)


def test_parse_encrypted_pdf_error(test_settings: Settings) -> None:
    """Test that encrypted PDFs raise FileParsingError."""
    parser = PDFParserService(settings=test_settings)
    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)

    with (
        patch.object(parser, "_extract_pdf_pages", return_value=(1, [], True)),
        pytest.raises(FileParsingError) as exc_info,
    ):
        parser.parse_bytes(content=pdf_bytes, filename="secret.pdf")
    assert "password-protected" in str(exc_info.value)


def test_parse_zero_pages_error(test_settings: Settings) -> None:
    """Test that PDFs reporting 0 pages raise EmptyDocumentError."""
    parser = PDFParserService(settings=test_settings)
    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)

    with (
        patch.object(parser, "_extract_pdf_pages", return_value=(0, [], False)),
        pytest.raises(EmptyDocumentError) as exc_info,
    ):
        parser.parse_bytes(content=pdf_bytes, filename="empty_pages.pdf")
    assert "0 pages" in str(exc_info.value)


@pytest.mark.asyncio
async def test_parse_document_image(test_settings: Settings) -> None:
    """Test parsing an image document using multimodal LLM extraction."""
    from tests.unit.test_llm import MockLLMClient

    mock_llm = MockLLMClient(response_text=SAMPLE_RESUME_TEXT)
    parser = PDFParserService(settings=test_settings, llm=mock_llm)

    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    parsed = await parser.parse_document(content=png_bytes, filename="resume.png")

    assert parsed.metadata.filename == "resume.png"
    assert parsed.metadata.page_count == 1
    assert parsed.contact_info.email == "alex.mercer@example.com"
    assert "Experience" in parsed.detected_sections
    assert len(parsed.skills) > 0
