"""Cover letter generation API route."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from resume_analyzer.api.dependencies import provide_cover_letter_service
from resume_analyzer.models.cover_letter import (
    CoverLetterRequest,
    CoverLetterResponse,
)
from resume_analyzer.services.cover_letter import CoverLetterService

cover_letter_router = APIRouter(prefix="/api/v1/generate", tags=["Cover Letter"])


@cover_letter_router.post(
    "/cover-letter",
    response_model=CoverLetterResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate a tailored cover letter",
    description=(
        "Uses Google Gemini to craft a compelling, customized cover letter "
        "bridging candidate qualifications with target job requirements."
    ),
)
async def generate_cover_letter_endpoint(
    payload: CoverLetterRequest,
    service: Annotated[CoverLetterService, Depends(provide_cover_letter_service)],
) -> CoverLetterResponse:
    """Generate a tailored cover letter from resume content and target role specifications."""
    return await service.generate_cover_letter(payload)
