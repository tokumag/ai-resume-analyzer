"""Unit tests for Resume Analysis Service and scoring heuristics."""

import pytest

from resume_analyzer.core.config import Settings
from resume_analyzer.models.analysis import AnalysisResult
from resume_analyzer.models.resume import (
    ContactInfo,
    DocumentMetadata,
    ParsedResume,
)
from resume_analyzer.services.analyzer import ResumeAnalysisService
from resume_analyzer.services.llm.base import BaseLLMClient
from resume_analyzer.services.parser import PDFParserService
from tests.fixtures.sample_resumes import (
    MOCK_ANALYSIS_RESULT,
    SAMPLE_RESUME_TEXT,
    create_mock_pdf_bytes,
)


class MockAnalysisLLMClient(BaseLLMClient):
    """Mock LLM client returning predefined MOCK_ANALYSIS_RESULT."""

    async def generate_text(
        self, prompt: str, system_instruction: str | None = None
    ) -> str:
        return "Mock response"

    async def generate_json(
        self,
        prompt: str,
        schema: type[AnalysisResult],
        system_instruction: str | None = None,
    ) -> AnalysisResult:
        return MOCK_ANALYSIS_RESULT

    async def extract_text_from_image(
        self,
        image_bytes: bytes,
        mime_type: str = "image/png",
    ) -> str:
        return SAMPLE_RESUME_TEXT


@pytest.mark.asyncio
async def test_analyzer_with_valid_pdf(test_settings: Settings) -> None:
    """Test full analysis orchestration with mock LLM client."""
    parser = PDFParserService(settings=test_settings)
    mock_llm = MockAnalysisLLMClient()
    analyzer = ResumeAnalysisService(
        parser_service=parser,
        llm_client=mock_llm,
        settings=test_settings,
    )

    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)
    result = await analyzer.analyze_pdf(
        content=pdf_bytes,
        filename="alex_mercer.pdf",
        target_role="Senior Backend Engineer",
    )

    assert result.filename == "alex_mercer.pdf"
    assert result.scores.overall == 88
    assert result.scores.impact == 90
    assert len(result.ats_checks) > 0

    # Ensure deterministic checks passed for well-formatted resume
    rule_names = [check.rule_name for check in result.ats_checks]
    assert "Email Address Found" in rule_names
    assert "Standard Section Headers" in rule_names


def test_deterministic_ats_checks_flawed_resume(test_settings: Settings) -> None:
    """Test that deterministic checks correctly flag missing items."""
    analyzer = ResumeAnalysisService(settings=test_settings)

    # Resume missing email, phone, and standard headers + contains buzzwords
    flawed_resume = ParsedResume(
        raw_text="Random notes without contact details or metrics. Responsible for synergy. Results-driven ninja and hard worker.",
        metadata=DocumentMetadata(
            filename="flawed.pdf",
            file_size_bytes=1024,
            page_count=5,  # Too long
            has_text_layer=True,
            word_count=50,  # Too short
            character_count=200,
        ),
        contact_info=ContactInfo(),  # No email, no phone
        detected_sections=[],  # No standard sections
    )

    checks = analyzer._run_deterministic_ats_checks(flawed_resume)
    failed_rules = {check.rule_name for check in checks if not check.passed}

    assert "Email Address Found" in failed_rules
    assert "Phone Number Found" in failed_rules
    assert "Standard Section Headers" in failed_rules
    assert "Resume Length" in failed_rules
    assert "Optimal Word Count" in failed_rules
    assert "Quantified Achievements" in failed_rules
    assert "Action-Oriented Language" in failed_rules
    assert "Avoid Overused Buzzwords" in failed_rules
