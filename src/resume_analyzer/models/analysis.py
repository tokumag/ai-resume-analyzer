"""Analysis result and ATS scoring domain models.

Defines schemas for holistic scoring, section feedback, ATS compliance rules,
actionable improvement suggestions, and target role alignment.
"""

from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SeverityLevel(StrEnum):
    """Impact severity of an ATS compliance finding."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class SuggestionCategory(StrEnum):
    """Category of resume improvement."""

    IMPACT = "impact"
    BREVITY = "brevity"
    STYLE = "style"
    STRUCTURE = "structure"
    SKILLS = "skills"
    GRAMMAR = "grammar"
    KEYWORDS = "keywords"
    FORMATTING = "formatting"
    CONTENT = "content"
    RELEVANCE = "relevance"
    ATS = "ats"
    GENERAL = "general"


class ScoreBreakdown(BaseModel):
    """Holistic resume scoring (0-100) broken down into five key dimensions."""

    model_config = ConfigDict(frozen=True)

    overall: int = Field(ge=0, le=100, description="Weighted composite score (0-100)")
    impact: int = Field(
        ge=0, le=100, description="Demonstration of results, metrics, achievements"
    )
    brevity: int = Field(
        ge=0, le=100, description="Conciseness, fluff elimination, page economy"
    )
    style: int = Field(
        ge=0, le=100, description="Action verbs, active voice, professional tone"
    )
    structure: int = Field(
        ge=0, le=100, description="Organization, section order, clarity"
    )
    skills_match: int = Field(
        ge=0, le=100, description="Skill variety, relevance, modern tech stack"
    )


class SectionFeedback(BaseModel):
    """Detailed evaluation and scoring for a specific resume section."""

    model_config = ConfigDict(frozen=True)

    section_name: str = Field(
        description="Name of section (e.g. 'Summary', 'Experience', 'Skills')"
    )
    score: int = Field(ge=0, le=100, description="Section rating (0-100)")
    strengths: list[str] = Field(
        default_factory=list, description="What the candidate did well in this section"
    )
    weaknesses: list[str] = Field(
        default_factory=list, description="Areas that need improvement"
    )
    recommendations: list[str] = Field(
        default_factory=list, description="Specific recommendations for this section"
    )

    @field_validator("strengths", "weaknesses", "recommendations", mode="before")
    @classmethod
    def _ensure_list_strings(cls, v: object) -> list[str]:
        if isinstance(v, str):
            return [v] if v.strip() else []
        if isinstance(v, list):
            return [str(item) for item in v]
        return []


class ATSCheck(BaseModel):
    """Specific ATS compliance check rule evaluation."""

    model_config = ConfigDict(frozen=True)

    passed: bool = Field(description="Whether this ATS rule passed")
    category: str = Field(
        description="Rule category (e.g. 'Format', 'Headers', 'Contact', 'Readability')"
    )
    rule_name: str = Field(description="Name of the ATS rule checked")
    issue: str | None = Field(default=None, description="Explanation if failed")
    suggestion: str | None = Field(
        default=None, description="Guidance to fix the issue"
    )
    severity: SeverityLevel = Field(
        default=SeverityLevel.MEDIUM, description="Impact level on ATS parsing"
    )

    @field_validator("severity", mode="before")
    @classmethod
    def _normalize_severity(cls, v: object) -> str:
        if isinstance(v, str):
            val = v.lower().strip()
            valid_values = {e.value for e in SeverityLevel}
            if val in valid_values:
                return val
            if "crit" in val:
                return "critical"
            if "high" in val or "warn" in val or "error" in val:
                return "high"
            if "low" in val or "minor" in val:
                return "low"
            if "info" in val or "hint" in val:
                return "info"
            return "medium"
        return "medium"


class ActionableSuggestion(BaseModel):
    """High-impact concrete suggestion for resume improvement with before/after examples."""

    model_config = ConfigDict(frozen=True)

    priority: int = Field(
        ge=1, le=5, description="Priority rank (1 = highest priority, 5 = lowest)"
    )
    category: SuggestionCategory = Field(description="Category of the suggestion")
    title: str = Field(description="Short summary of the suggestion")
    current_text: str | None = Field(
        default=None, description="Original excerpt from the resume"
    )
    improved_text: str | None = Field(
        default=None, description="Rewritten, high-impact version"
    )
    rationale: str = Field(
        description="Explanation of why this improvement strengthens the resume"
    )

    @field_validator("category", mode="before")
    @classmethod
    def _normalize_category(cls, v: object) -> str:
        if isinstance(v, str):
            val = v.lower().strip()
            synonyms: dict[str, str] = {
                "keyword": "keywords",
                "format": "formatting",
                "layout": "structure",
                "metric": "impact",
                "metrics": "impact",
                "quantifiable": "impact",
                "concise": "brevity",
                "conciseness": "brevity",
                "tone": "style",
                "spelling": "grammar",
                "skill": "skills",
                "tech": "skills",
                "technical": "skills",
            }
            val = synonyms.get(val, val)
            valid_values = {e.value for e in SuggestionCategory}
            if val in valid_values:
                return val
            if "skill" in val or "kw" in val or "word" in val:
                return "skills"
            if "format" in val or "layout" in val:
                return "structure"
            return "impact"
        return "impact"


class KeywordAnalysis(BaseModel):
    """Evaluation of technical and domain keywords present vs. missing."""

    model_config = ConfigDict(frozen=True)

    found_keywords: list[str] = Field(
        default_factory=list, description="Relevant keywords present in the resume"
    )
    missing_keywords: list[str] = Field(
        default_factory=list,
        description="Key industry or role keywords missing from the resume",
    )
    recommended_keywords: list[str] = Field(
        default_factory=list,
        description="High-value trending keywords recommended for the candidate's domain",
    )
    match_percentage: int = Field(
        ge=0, le=100, description="Keyword coverage / alignment percentage"
    )

    @field_validator(
        "found_keywords", "missing_keywords", "recommended_keywords", mode="before"
    )
    @classmethod
    def _ensure_keywords_list(cls, v: object) -> list[str]:
        if isinstance(v, str):
            return [k.strip() for k in v.split(",") if k.strip()]
        if isinstance(v, list):
            return [str(item) for item in v]
        return []


class TargetRoleFit(BaseModel):
    """Tailored feedback when a specific job description or target role is provided."""

    model_config = ConfigDict(frozen=True)

    target_role: str = Field(
        description="The target job title or role evaluated against"
    )
    alignment_score: int = Field(
        ge=0, le=100, description="How well the resume fits this role"
    )
    key_strengths: list[str] = Field(
        default_factory=list, description="Strong matching qualifications"
    )
    critical_gaps: list[str] = Field(
        default_factory=list,
        description="Qualifications or experience missing for this role",
    )
    tailoring_advice: list[str] = Field(
        default_factory=list,
        description="Actionable tips to tailor the resume for this position",
    )

    @field_validator(
        "key_strengths", "critical_gaps", "tailoring_advice", mode="before"
    )
    @classmethod
    def _ensure_role_fit_lists(cls, v: object) -> list[str]:
        if isinstance(v, str):
            return [v] if v.strip() else []
        if isinstance(v, list):
            return [str(item) for item in v]
        return []


class AnalysisResult(BaseModel):
    """Complete resume analysis report response."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(
        default_factory=lambda: str(uuid4()), description="Unique analysis report ID"
    )
    timestamp: str = Field(
        default_factory=lambda: datetime.now(UTC).isoformat(),
        description="ISO 8601 UTC timestamp of analysis",
    )
    filename: str = Field(
        default="resume.pdf", description="Name of the analyzed resume file"
    )
    summary: str = Field(
        description="Executive summary of the candidate's profile and overall impression"
    )
    scores: ScoreBreakdown = Field(description="Holistic score and category subscores")
    section_feedbacks: list[SectionFeedback] = Field(
        default_factory=list,
        description="Detailed feedback per resume section",
    )
    ats_checks: list[ATSCheck] = Field(
        default_factory=list,
        description="Automated ATS compatibility checks",
    )
    suggestions: list[ActionableSuggestion] = Field(
        default_factory=list,
        description="Ranked actionable rewrite suggestions",
    )
    keyword_analysis: KeywordAnalysis = Field(
        description="Keyword extraction and density analysis",
    )
    target_role_fit: TargetRoleFit | None = Field(
        default=None,
        description="Alignment analysis if target role/job description was supplied",
    )
