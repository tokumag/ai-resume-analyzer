"""Domain models for AI Cover Letter generation."""

from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class CoverLetterTone(StrEnum):
    """Tone of voice for the generated cover letter."""

    PROFESSIONAL = "professional"
    EXECUTIVE = "executive"
    CONVERSATIONAL = "conversational"
    ENTHUSIASTIC = "enthusiastic"
    TECHNICAL = "technical"


class CoverLetterRequest(BaseModel):
    """Request payload for generating a tailored cover letter."""

    model_config = ConfigDict(frozen=True)

    resume_text: str = Field(
        min_length=20,
        description="Full text extracted from the candidate's resume",
    )
    target_role: str = Field(
        min_length=2,
        description="Target job title or position applied for",
    )
    company_name: str | None = Field(
        default=None,
        description="Target company or organization name",
    )
    job_description: str | None = Field(
        default=None,
        description="Target job description requirements or posting details",
    )
    tone: CoverLetterTone = Field(
        default=CoverLetterTone.PROFESSIONAL,
        description="Desired tone of voice",
    )
    applicant_name: str | None = Field(
        default=None,
        description="Candidate's full name",
    )


class CoverLetterResponse(BaseModel):
    """Generated cover letter result."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(
        default_factory=lambda: str(uuid4()),
        description="Unique generation ID",
    )
    timestamp: str = Field(
        default_factory=lambda: datetime.now(UTC).isoformat(),
        description="ISO 8601 UTC generation timestamp",
    )
    target_role: str = Field(description="Target role title")
    company_name: str | None = Field(default=None, description="Target company name")
    tone: CoverLetterTone = Field(description="Applied tone")
    cover_letter_markdown: str = Field(
        description="Complete generated cover letter in Markdown format"
    )
    word_count: int = Field(ge=0, description="Total word count of the cover letter")
    key_highlights: list[str] = Field(
        default_factory=list,
        description="Key candidate accomplishments highlighted in the letter",
    )
