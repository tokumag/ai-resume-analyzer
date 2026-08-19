"""Unit tests for Report Generator Service."""

from resume_analyzer.services.reporter import ReportGeneratorService
from tests.fixtures.sample_resumes import MOCK_ANALYSIS_RESULT


def test_generate_html_report() -> None:
    """Test generating a standalone printable HTML report from AnalysisResult."""
    service = ReportGeneratorService()
    html_out = service.generate_html_report(MOCK_ANALYSIS_RESULT)

    assert "<!DOCTYPE html>" in html_out
    assert "ResumeAI Analysis Report" in html_out
    assert "test_resume.pdf" in html_out
    assert "Overall Resume Score" in html_out
    assert "88" in html_out  # overall score
    assert "Impact &amp; Metrics" in html_out or "Impact & Metrics" in html_out
    assert "Standard Section Headers" in html_out
    assert "Expand on Kafka pipeline scale" in html_out
    assert "window.print()" in html_out
