"""FastAPI dependency injection providers.

Enables clean separation of concerns and easy swapping of services
(e.g., substituting MockLLMClient for testing).
"""

from typing import Annotated

from fastapi import Depends

from resume_analyzer.core.config import Settings, get_settings
from resume_analyzer.services.analyzer import ResumeAnalysisService
from resume_analyzer.services.comparison import ResumeComparisonService
from resume_analyzer.services.cover_letter import CoverLetterService
from resume_analyzer.services.llm.base import BaseLLMClient
from resume_analyzer.services.llm.gemini import GeminiClient
from resume_analyzer.services.parser import PDFParserService


def provide_settings() -> Settings:
    """Dependency provider for application Settings."""
    return get_settings()


def provide_llm_client(
    settings: Annotated[Settings, Depends(provide_settings)],
) -> BaseLLMClient:
    """Dependency provider for BaseLLMClient (defaults to GeminiClient)."""
    return GeminiClient(settings=settings)


def provide_pdf_parser(
    settings: Annotated[Settings, Depends(provide_settings)],
    llm: Annotated[BaseLLMClient, Depends(provide_llm_client)],
) -> PDFParserService:
    """Dependency provider for PDFParserService."""
    return PDFParserService(settings=settings, llm=llm)


def provide_analyzer_service(
    parser: Annotated[PDFParserService, Depends(provide_pdf_parser)],
    llm: Annotated[BaseLLMClient, Depends(provide_llm_client)],
    settings: Annotated[Settings, Depends(provide_settings)],
) -> ResumeAnalysisService:
    """Dependency provider for ResumeAnalysisService."""
    return ResumeAnalysisService(
        parser_service=parser,
        llm_client=llm,
        settings=settings,
    )


def provide_comparison_service(
    analyzer: Annotated[ResumeAnalysisService, Depends(provide_analyzer_service)],
    settings: Annotated[Settings, Depends(provide_settings)],
) -> ResumeComparisonService:
    """Dependency provider for ResumeComparisonService."""
    return ResumeComparisonService(
        analysis_service=analyzer,
        settings=settings,
    )


def provide_cover_letter_service(
    llm: Annotated[BaseLLMClient, Depends(provide_llm_client)],
    settings: Annotated[Settings, Depends(provide_settings)],
) -> CoverLetterService:
    """Dependency provider for CoverLetterService."""
    return CoverLetterService(
        llm_client=llm,
        settings=settings,
    )
