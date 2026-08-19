"""Domain models for multi-resume comparison and candidate benchmarking."""

from datetime import UTC, datetime
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class ScoreDiff(BaseModel):
    """Score delta between two resumes or revisions."""

    model_config = ConfigDict(frozen=True)

    overall: int = Field(description="Overall score delta (+/-)")
    impact: int = Field(description="Impact score delta")
    brevity: int = Field(description="Brevity score delta")
    style: int = Field(description="Style score delta")
    structure: int = Field(description="Structure score delta")
    skills_match: int = Field(description="Skills match score delta")


class CandidateRank(BaseModel):
    """Ranked benchmark entry for a specific candidate resume."""

    model_config = ConfigDict(frozen=True)

    rank: int = Field(ge=1, description="1-indexed candidate ranking position")
    filename: str = Field(description="Resume PDF filename")
    candidate_name: str | None = Field(
        default=None, description="Candidate name if detected"
    )
    overall_score: int = Field(
        ge=0, le=100, description="Overall ATS & holistic score (0-100)"
    )
    alignment_score: int = Field(
        ge=0, le=100, description="Alignment with target role/job description (0-100)"
    )
    top_strengths: list[str] = Field(
        default_factory=list, description="Top standout qualifications"
    )
    critical_gaps: list[str] = Field(
        default_factory=list, description="Missing requirements or weak areas"
    )
    analysis_id: str = Field(description="UUID of the individual analysis result")


class ComparisonResult(BaseModel):
    """Comprehensive benchmark comparison result across multiple resumes."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(
        default_factory=lambda: str(uuid4()),
        description="Unique identifier for this comparison run",
    )
    timestamp: str = Field(
        default_factory=lambda: datetime.now(UTC).isoformat(),
        description="ISO 8601 UTC timestamp of comparison",
    )
    target_role: str | None = Field(
        default=None, description="Evaluated target job title"
    )
    candidate_count: int = Field(ge=1, description="Number of resumes compared")
    top_ranked_candidate: str = Field(
        description="Filename or name of the highest scoring candidate"
    )
    ranking: list[CandidateRank] = Field(
        description="Rank-ordered candidate evaluations"
    )
    comparative_summary: str = Field(
        description="Executive summary comparing candidate strengths and recommending top match"
    )
