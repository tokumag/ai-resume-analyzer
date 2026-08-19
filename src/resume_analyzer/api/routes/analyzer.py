"""Resume parsing and analysis API endpoints.

Handles PDF and image file uploads (PNG, JPEG, WEBP), runs AI-powered resume analysis,
ATS compatibility checks, and returns structured evaluations.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from resume_analyzer.api.dependencies import (
    provide_analyzer_service,
    provide_pdf_parser,
)
from resume_analyzer.models.analysis import AnalysisResult
from resume_analyzer.models.resume import ParsedResume
from resume_analyzer.services.analyzer import ResumeAnalysisService
from resume_analyzer.services.parser import PDFParserService

router = APIRouter(prefix="/api/v1", tags=["Resume Analyzer"])


@router.post(
    "/parse",
    response_model=ParsedResume,
    status_code=status.HTTP_200_OK,
    summary="Parse Resume Document",
    description="Upload a PDF or image resume (.pdf, .png, .jpg, .jpeg, .webp) to extract structured sections, contact information, skills, and metadata.",
)
async def parse_resume(
    file: Annotated[
        UploadFile,
        File(description="Resume document (PDF, PNG, JPG, WEBP)"),
    ],
    parser_service: Annotated[PDFParserService, Depends(provide_pdf_parser)],
) -> ParsedResume:
    """Parse an uploaded resume file into structured domain components."""
    content = await file.read()
    filename = file.filename or "resume.pdf"
    return await parser_service.parse_document(content=content, filename=filename)


@router.post(
    "/analyze",
    response_model=AnalysisResult,
    status_code=status.HTTP_200_OK,
    summary="Analyze Resume with AI",
    description=(
        "Upload a PDF or image resume (.pdf, .png, .jpg, .jpeg, .webp) for full AI analysis with Google Gemini. "
        "Returns holistic scores (0-100), ATS checks, section feedback, "
        "actionable rewrite suggestions, and optional target role alignment."
    ),
)
async def analyze_resume(
    file: Annotated[
        UploadFile,
        File(description="Resume document (PDF, PNG, JPG, WEBP)"),
    ],
    analyzer_service: Annotated[
        ResumeAnalysisService, Depends(provide_analyzer_service)
    ],
    target_role: Annotated[
        str | None,
        Form(
            description="Optional target job title or role (e.g. 'Senior Backend Engineer')"
        ),
    ] = None,
    job_description: Annotated[
        str | None,
        Form(
            description="Optional full target job description text for keyword and qualification matching"
        ),
    ] = None,
) -> AnalysisResult:
    """Analyze an uploaded resume and produce structured feedback."""
    content = await file.read()
    filename = file.filename or "resume.pdf"
    return await analyzer_service.analyze_document(
        content=content,
        filename=filename,
        target_role=target_role,
        job_description=job_description,
    )
