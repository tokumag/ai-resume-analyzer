"""Unit tests for Resume Comparison Service and benchmarking."""

from unittest.mock import patch

import pytest

from resume_analyzer.models.analysis import ScoreBreakdown
from resume_analyzer.services.analyzer import ResumeAnalysisService
from resume_analyzer.services.comparison import ResumeComparisonService
from tests.fixtures.sample_resumes import (
    MOCK_ANALYSIS_RESULT,
    SAMPLE_RESUME_TEXT,
    create_mock_pdf_bytes,
)


@pytest.mark.asyncio
async def test_comparison_service_ranking() -> None:
    """Test comparative candidate evaluation and rank sorting."""
    # Create two mock analysis results with different scores
    result_high = MOCK_ANALYSIS_RESULT.model_copy(
        update={
            "filename": "alice_resume.pdf",
            "scores": ScoreBreakdown(
                overall=95,
                impact=95,
                brevity=90,
                style=95,
                structure=95,
                skills_match=95,
            ),
        }
    )
    result_med = MOCK_ANALYSIS_RESULT.model_copy(
        update={
            "filename": "bob_resume.pdf",
            "scores": ScoreBreakdown(
                overall=78,
                impact=75,
                brevity=80,
                style=78,
                structure=80,
                skills_match=75,
            ),
        }
    )

    pdf_alice = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)
    pdf_bob = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)

    mock_analyzer = ResumeAnalysisService()
    service = ResumeComparisonService(analysis_service=mock_analyzer)

    with patch.object(
        mock_analyzer,
        "analyze_document",
        side_effect=[result_med, result_high],
    ):
        comparison = await service.compare_resumes(
            files=[
                (pdf_bob, "bob_resume.pdf"),
                (pdf_alice, "alice_resume.pdf"),
            ],
            target_role="Lead Architect",
        )

    assert comparison.candidate_count == 2
    assert comparison.top_ranked_candidate == "alice_resume.pdf"
    assert comparison.ranking[0].rank == 1
    assert comparison.ranking[0].filename == "alice_resume.pdf"
    assert comparison.ranking[0].overall_score == 95
    assert comparison.ranking[1].rank == 2
    assert comparison.ranking[1].filename == "bob_resume.pdf"
    assert comparison.ranking[1].overall_score == 78


@pytest.mark.asyncio
async def test_comparison_service_empty_input() -> None:
    """Test that calling compare_resumes with empty files raises ValueError."""
    service = ResumeComparisonService()
    with pytest.raises(ValueError, match="At least one resume file"):
        await service.compare_resumes(files=[])


def test_calculate_score_diff() -> None:
    """Test calculating score deltas between revisions."""
    service = ResumeComparisonService()

    before = MOCK_ANALYSIS_RESULT.model_copy(
        update={
            "scores": ScoreBreakdown(
                overall=70,
                impact=65,
                brevity=70,
                style=75,
                structure=70,
                skills_match=70,
            )
        }
    )
    after = MOCK_ANALYSIS_RESULT.model_copy(
        update={
            "scores": ScoreBreakdown(
                overall=88,
                impact=85,
                brevity=85,
                style=90,
                structure=88,
                skills_match=85,
            )
        }
    )

    diff = service.calculate_score_diff(before, after)
    assert diff.overall == 18
    assert diff.impact == 20
    assert diff.brevity == 15
    assert diff.style == 15
    assert diff.structure == 18
    assert diff.skills_match == 15
