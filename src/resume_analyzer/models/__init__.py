"""Domain models for the AI Resume Analyzer application."""

from resume_analyzer.models.analysis import (
    ActionableSuggestion,
    AnalysisResult,
    ATSCheck,
    KeywordAnalysis,
    ScoreBreakdown,
    SectionFeedback,
    SeverityLevel,
    SuggestionCategory,
    TargetRoleFit,
)
from resume_analyzer.models.comparison import (
    CandidateRank,
    ComparisonResult,
    ScoreDiff,
)
from resume_analyzer.models.cover_letter import (
    CoverLetterRequest,
    CoverLetterResponse,
    CoverLetterTone,
)
from resume_analyzer.models.resume import (
    Certification,
    ContactInfo,
    DocumentMetadata,
    Education,
    ParsedResume,
    Project,
    SkillCategory,
    WorkExperience,
)

__all__ = [
    "ATSCheck",
    "ActionableSuggestion",
    "AnalysisResult",
    "CandidateRank",
    "Certification",
    "ComparisonResult",
    "ContactInfo",
    "CoverLetterRequest",
    "CoverLetterResponse",
    "CoverLetterTone",
    "DocumentMetadata",
    "Education",
    "KeywordAnalysis",
    "ParsedResume",
    "Project",
    "ScoreBreakdown",
    "ScoreDiff",
    "SectionFeedback",
    "SeverityLevel",
    "SkillCategory",
    "SuggestionCategory",
    "TargetRoleFit",
    "WorkExperience",
]
