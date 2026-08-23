"""Cover Letter Generator Service.

Uses Google Gemini to craft bespoke, high-converting cover letters tailored to
specific job descriptions and candidate background.
"""

import logging

from resume_analyzer.core.config import Settings, get_settings
from resume_analyzer.models.cover_letter import (
    CoverLetterRequest,
    CoverLetterResponse,
)
from resume_analyzer.services.llm.base import BaseLLMClient
from resume_analyzer.services.llm.gemini import GeminiClient

logger = logging.getLogger(__name__)

COVER_LETTER_SYSTEM_INSTRUCTION = """\
You are an elite Career Strategist and Executive Headhunter specializing in crafting compelling, high-converting cover letters for modern tech and leadership roles.

Your writing guidelines:
1. Hook the reader immediately with a strong, quantifiable value proposition in the opening paragraph.
2. Form a powerful bridge between the candidate's exact achievements and the specific requirements of the target role/job description.
3. Never use generic cliches (e.g. "I am writing to express my interest"). Use dynamic, high-impact phrasing.
4. Highlight 2-3 standout metrics or achievements from the resume.
5. Provide a professional closing with a clear, confident call to action.
6. Return a valid JSON matching the CoverLetterResponse schema.
"""


class CoverLetterService:
    """Service for generating tailored cover letters using LLMs."""

    def __init__(
        self,
        llm_client: BaseLLMClient | None = None,
        settings: Settings | None = None,
    ) -> None:
        """Initialize the cover letter service.

        Args:
            llm_client: LLM client instance (defaults to GeminiClient).
            settings: Application settings.
        """
        self.settings = settings or get_settings()
        self.llm = llm_client or GeminiClient(settings=self.settings)

    async def generate_cover_letter(
        self,
        request: CoverLetterRequest,
    ) -> CoverLetterResponse:
        """Generate a tailored cover letter based on resume text and target role.

        Args:
            request: CoverLetterRequest containing resume text, role, company, and tone.

        Returns:
            CoverLetterResponse with the generated letter and highlights.
        """
        logger.info(
            "Generating cover letter for role '%s' at '%s' with tone '%s'...",
            request.target_role,
            request.company_name or "Target Company",
            request.tone.value,
        )

        prompt_lines = [
            f"Candidate Name: {request.applicant_name or 'Candidate'}",
            f"Target Role: {request.target_role}",
            f"Target Company: {request.company_name or 'Hiring Company'}",
            f"Tone: {request.tone.value}",
            "",
            "--- RESUME BACKGROUND ---",
            request.resume_text,
            "--- END RESUME BACKGROUND ---",
            "",
        ]

        if request.job_description:
            prompt_lines.extend(
                [
                    "--- TARGET JOB DESCRIPTION ---",
                    request.job_description,
                    "--- END TARGET JOB DESCRIPTION ---",
                    "",
                ]
            )

        prompt_lines.append(
            "Please generate a complete, persuasive cover letter adhering to the candidate's background and target role."
        )

        prompt = "\n".join(prompt_lines)

        response = await self.llm.generate_json(
            prompt=prompt,
            schema=CoverLetterResponse,
            system_instruction=COVER_LETTER_SYSTEM_INSTRUCTION,
        )

        # Update word count and attributes accurately if needed
        word_count = len(response.cover_letter_markdown.split())
        return response.model_copy(
            update={
                "target_role": request.target_role,
                "company_name": request.company_name,
                "tone": request.tone,
                "word_count": word_count,
            }
        )
