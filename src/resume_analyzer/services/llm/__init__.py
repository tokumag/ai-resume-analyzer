"""LLM client integrations and prompt templates."""

from resume_analyzer.services.llm.base import BaseLLMClient
from resume_analyzer.services.llm.gemini import GeminiClient
from resume_analyzer.services.llm.prompts import (
    RESUME_ANALYSIS_SYSTEM_INSTRUCTION,
    build_resume_analysis_prompt,
)

__all__ = [
    "RESUME_ANALYSIS_SYSTEM_INSTRUCTION",
    "BaseLLMClient",
    "GeminiClient",
    "build_resume_analysis_prompt",
]
