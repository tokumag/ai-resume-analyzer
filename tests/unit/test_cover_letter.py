"""Unit tests for Cover Letter Generation service and models."""

from unittest.mock import AsyncMock

import pytest

from resume_analyzer.models.cover_letter import (
    CoverLetterRequest,
    CoverLetterResponse,
    CoverLetterTone,
)
from resume_analyzer.services.cover_letter import CoverLetterService
from tests.fixtures.sample_resumes import (
    MOCK_COVER_LETTER_RESPONSE,
    SAMPLE_RESUME_TEXT,
)


def test_cover_letter_model_validation() -> None:
    """Test validation and default values for CoverLetter models."""
    req = CoverLetterRequest(
        resume_text=SAMPLE_RESUME_TEXT,
        target_role="Senior Python Engineer",
        company_name="Acme Corp",
        tone=CoverLetterTone.EXECUTIVE,
    )
    assert req.target_role == "Senior Python Engineer"
    assert req.company_name == "Acme Corp"
    assert req.tone == CoverLetterTone.EXECUTIVE

    res = CoverLetterResponse(
        target_role="Senior Python Engineer",
        tone=CoverLetterTone.EXECUTIVE,
        cover_letter_markdown="Dear Hiring Manager,\n\nI am excited...",
        word_count=5,
    )
    assert res.target_role == "Senior Python Engineer"
    assert res.word_count == 5
    assert len(res.id) > 0


@pytest.mark.asyncio
async def test_cover_letter_service_generation() -> None:
    """Test CoverLetterService orchestration and result parsing."""
    mock_llm = AsyncMock()
    mock_llm.generate_json.return_value = MOCK_COVER_LETTER_RESPONSE

    service = CoverLetterService(llm_client=mock_llm)
    req = CoverLetterRequest(
        resume_text=SAMPLE_RESUME_TEXT,
        target_role="Senior Backend Engineer",
        company_name="Acme Corp",
        job_description="FastAPI and Docker required.",
        tone=CoverLetterTone.PROFESSIONAL,
    )

    response = await service.generate_cover_letter(req)

    assert response.target_role == "Senior Backend Engineer"
    assert response.company_name == "Acme Corp"
    assert response.tone == CoverLetterTone.PROFESSIONAL
    assert "Acme Corp" in response.cover_letter_markdown
    assert response.word_count > 0
    mock_llm.generate_json.assert_awaited_once()
