"""FastAPI routes for report export and printable summaries."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import HTMLResponse

from resume_analyzer.models.analysis import AnalysisResult
from resume_analyzer.services.reporter import ReportGeneratorService

reporter_router = APIRouter(prefix="/api/v1/export", tags=["Export"])


def provide_reporter_service() -> ReportGeneratorService:
    """Dependency provider for ReportGeneratorService."""
    return ReportGeneratorService()


@reporter_router.post(
    "/report",
    response_class=HTMLResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate printable HTML report from analysis data",
    description="Accepts an AnalysisResult object and renders a standalone, printable HTML document.",
)
async def generate_report_html(
    analysis: AnalysisResult,
    reporter_service: Annotated[
        ReportGeneratorService, Depends(provide_reporter_service)
    ],
) -> HTMLResponse:
    """Render a standalone printable report from analysis result."""
    html_content = reporter_service.generate_html_report(analysis)
    return HTMLResponse(content=html_content, status_code=status.HTTP_200_OK)
