"""FastAPI route for multi-resume comparison and candidate benchmarking."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from resume_analyzer.api.dependencies import (
    provide_comparison_service,
    provide_settings,
)
from resume_analyzer.core.config import Settings
from resume_analyzer.models.comparison import ComparisonResult
from resume_analyzer.services.comparison import ResumeComparisonService
from resume_analyzer.utils.file_validators import validate_document_file

comparison_router = APIRouter(prefix="/api/v1", tags=["Comparison"])


@comparison_router.post(
    "/compare",
    response_model=ComparisonResult,
    status_code=status.HTTP_200_OK,
    summary="Compare and rank multiple candidate resumes",
    description="Uploads 2 or more PDF or image resumes (.pdf, .png, .jpg, .jpeg, .webp) and returns ranked candidate evaluations against a target job role.",
)
async def compare_resumes(
    files: Annotated[
        list[UploadFile],
        File(description="2 or more resume files (PDF, PNG, JPG, WEBP)"),
    ],
    target_role: Annotated[
        str | None,
        Form(description="Optional target job title to benchmark against"),
    ] = None,
    job_description: Annotated[
        str | None,
        Form(description="Optional target job description or requirements text"),
    ] = None,
    settings: Annotated[Settings, Depends(provide_settings)] = None,  # type: ignore[assignment]
    comparison_service: Annotated[
        ResumeComparisonService, Depends(provide_comparison_service)
    ] = None,  # type: ignore[assignment]
) -> ComparisonResult:
    """Compare multiple resumes concurrently and rank them."""
    file_payloads: list[tuple[bytes, str]] = []

    for file in files:
        content = await file.read()
        filename = file.filename or "candidate_resume.pdf"
        validate_document_file(
            filename=filename,
            content=content,
            max_size_bytes=settings.max_file_size_bytes,
        )
        file_payloads.append((content, filename))

    return await comparison_service.compare_resumes(
        files=file_payloads,
        target_role=target_role,
        job_description=job_description,
    )
