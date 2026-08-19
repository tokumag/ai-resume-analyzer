"""Resume Analysis Service.

Coordinates document parsing, LLM evaluation, deterministic ATS heuristics,
and structured feedback generation.
"""

import logging
import re
from uuid import uuid4

from resume_analyzer.core.config import Settings, get_settings
from resume_analyzer.models.analysis import (
    AnalysisResult,
    ATSCheck,
    SeverityLevel,
)
from resume_analyzer.models.resume import ParsedResume
from resume_analyzer.services.llm.base import BaseLLMClient
from resume_analyzer.services.llm.gemini import GeminiClient
from resume_analyzer.services.llm.prompts import (
    RESUME_ANALYSIS_SYSTEM_INSTRUCTION,
    build_resume_analysis_prompt,
)
from resume_analyzer.services.parser import PDFParserService

logger = logging.getLogger(__name__)

# Heuristics: Strong action verbs commonly recommended for ATS & Impact
STRONG_ACTION_VERBS = {
    "accelerated",
    "achieved",
    "architected",
    "automated",
    "built",
    "spearheaded",
    "designed",
    "developed",
    "directed",
    "engineered",
    "established",
    "executed",
    "generated",
    "implemented",
    "increased",
    "launched",
    "led",
    "mentored",
    "optimized",
    "orchestrated",
    "reduced",
    "scaled",
    "streamlined",
    "transformed",
}

# Weak phrases to flag
WEAK_PHRASES = [
    "responsible for",
    "duties included",
    "worked on",
    "helped with",
    "assisted in",
    "handled",
]

# Overused buzzwords & clichés to avoid in modern resumes
BUZZWORDS = [
    "synergy",
    "thought leader",
    "hard worker",
    "go-getter",
    "team player",
    "results-driven",
    "out of the box",
    "detail-oriented",
    "self-starter",
    "guru",
    "ninja",
    "rockstar",
]


class ResumeAnalysisService:
    """Core orchestration service for resume analysis and ATS scoring."""

    def __init__(
        self,
        parser_service: PDFParserService | None = None,
        llm_client: BaseLLMClient | None = None,
        settings: Settings | None = None,
    ) -> None:
        """Initialize the resume analysis service with dependencies.

        Args:
            parser_service: Parser service instance.
            llm_client: LLM client instance (e.g. GeminiClient).
            settings: Application settings.
        """
        self.settings = settings or get_settings()
        self.llm = llm_client or GeminiClient(settings=self.settings)
        self.parser = parser_service or PDFParserService(
            settings=self.settings, llm=self.llm
        )
        if self.parser.llm is None:
            self.parser.llm = self.llm

    async def analyze_document(
        self,
        content: bytes,
        filename: str = "resume.pdf",
        target_role: str | None = None,
        job_description: str | None = None,
    ) -> AnalysisResult:
        """Parse a PDF or Image resume and perform complete AI + heuristic analysis.

        Args:
            content: Raw file bytes (PDF or Image).
            filename: Name of the uploaded file.
            target_role: Optional target job title.
            job_description: Optional target job description text.

        Returns:
            Comprehensive AnalysisResult report.
        """
        parsed_resume = await self.parser.parse_document(
            content=content, filename=filename
        )
        return await self.analyze_parsed_resume(
            parsed_resume=parsed_resume,
            target_role=target_role,
            job_description=job_description,
        )

    async def analyze_pdf(
        self,
        content: bytes,
        filename: str = "resume.pdf",
        target_role: str | None = None,
        job_description: str | None = None,
    ) -> AnalysisResult:
        """Parse a PDF resume and perform complete AI + heuristic analysis."""
        return await self.analyze_document(
            content=content,
            filename=filename,
            target_role=target_role,
            job_description=job_description,
        )

    async def analyze_parsed_resume(
        self,
        parsed_resume: ParsedResume,
        target_role: str | None = None,
        job_description: str | None = None,
    ) -> AnalysisResult:
        """Perform analysis on an already parsed resume object.

        Args:
            parsed_resume: Parsed resume domain object.
            target_role: Optional target job title.
            job_description: Optional target job description text.

        Returns:
            Comprehensive AnalysisResult report.
        """
        # 1. Run local deterministic ATS heuristics
        deterministic_ats_checks = self._run_deterministic_ats_checks(parsed_resume)

        # 2. Build LLM prompt
        prompt = build_resume_analysis_prompt(
            resume_text=parsed_resume.raw_text,
            target_role=target_role,
            job_description=job_description,
        )

        # 3. Call LLM for structured analysis
        llm_result = await self.llm.generate_json(
            prompt=prompt,
            schema=AnalysisResult,
            system_instruction=RESUME_ANALYSIS_SYSTEM_INSTRUCTION,
        )

        # 4. Merge deterministic checks with LLM ATS findings (avoiding duplicates)
        combined_ats_checks = list(deterministic_ats_checks)
        existing_rules = {check.rule_name.lower() for check in combined_ats_checks}

        for check in llm_result.ats_checks:
            if check.rule_name.lower() not in existing_rules:
                combined_ats_checks.append(check)
                existing_rules.add(check.rule_name.lower())

        # 5. Assemble final unified result
        return AnalysisResult(
            id=str(uuid4()),
            filename=parsed_resume.metadata.filename,
            summary=llm_result.summary,
            scores=llm_result.scores,
            section_feedbacks=llm_result.section_feedbacks,
            ats_checks=combined_ats_checks,
            suggestions=llm_result.suggestions,
            keyword_analysis=llm_result.keyword_analysis,
            target_role_fit=llm_result.target_role_fit,
        )

    def _run_deterministic_ats_checks(self, resume: ParsedResume) -> list[ATSCheck]:
        """Execute deterministic rule-based checks directly on the document structure."""
        checks: list[ATSCheck] = []

        # Check 1: Contact Info - Email Presence
        if resume.contact_info.email:
            checks.append(
                ATSCheck(
                    passed=True,
                    category="Contact Information",
                    rule_name="Email Address Found",
                    severity=SeverityLevel.CRITICAL,
                ),
            )
        else:
            checks.append(
                ATSCheck(
                    passed=False,
                    category="Contact Information",
                    rule_name="Email Address Found",
                    issue="No valid email address was detected in the resume header.",
                    suggestion="Add a professional email address clearly near the top of your resume.",
                    severity=SeverityLevel.CRITICAL,
                ),
            )

        # Check 2: Contact Info - Phone Presence
        if resume.contact_info.phone:
            checks.append(
                ATSCheck(
                    passed=True,
                    category="Contact Information",
                    rule_name="Phone Number Found",
                    severity=SeverityLevel.HIGH,
                ),
            )
        else:
            checks.append(
                ATSCheck(
                    passed=False,
                    category="Contact Information",
                    rule_name="Phone Number Found",
                    issue="No phone number was detected.",
                    suggestion="Include a reachable phone number with area/country code.",
                    severity=SeverityLevel.HIGH,
                ),
            )

        # Check 3: Essential Section Headers
        essential_sections = {"Experience", "Education", "Skills"}
        detected_set = set(resume.detected_sections)
        missing_sections = essential_sections - detected_set

        if not missing_sections:
            checks.append(
                ATSCheck(
                    passed=True,
                    category="Structure",
                    rule_name="Standard Section Headers",
                    severity=SeverityLevel.HIGH,
                ),
            )
        else:
            checks.append(
                ATSCheck(
                    passed=False,
                    category="Structure",
                    rule_name="Standard Section Headers",
                    issue=f"Missing standard section headers: {', '.join(sorted(missing_sections))}.",
                    suggestion="Use conventional section headers (e.g. 'Work Experience', 'Education', 'Skills') so ATS parsers can categorize your qualifications.",
                    severity=SeverityLevel.HIGH,
                ),
            )

        # Check 4: Page Count
        page_count = resume.metadata.page_count
        if 1 <= page_count <= 2:
            checks.append(
                ATSCheck(
                    passed=True,
                    category="Formatting",
                    rule_name="Resume Length",
                    severity=SeverityLevel.MEDIUM,
                ),
            )
        else:
            checks.append(
                ATSCheck(
                    passed=False,
                    category="Formatting",
                    rule_name="Resume Length",
                    issue=f"Resume is {page_count} pages long.",
                    suggestion="Aim for a 1-page resume (or 2 pages for senior/10+ years experience). Overly long resumes reduce recruiter retention.",
                    severity=SeverityLevel.MEDIUM,
                ),
            )

        # Check 5: Word Count Density
        word_count = resume.metadata.word_count
        if 250 <= word_count <= 1200:
            checks.append(
                ATSCheck(
                    passed=True,
                    category="Content Density",
                    rule_name="Optimal Word Count",
                    severity=SeverityLevel.LOW,
                ),
            )
        else:
            issue_msg = (
                "Resume has too few words (<250)."
                if word_count < 250
                else "Resume is too wordy (>1200 words)."
            )
            checks.append(
                ATSCheck(
                    passed=False,
                    category="Content Density",
                    rule_name="Optimal Word Count",
                    issue=issue_msg,
                    suggestion="Ideal resume length is between 350 and 800 words for balanced depth and conciseness.",
                    severity=SeverityLevel.LOW,
                ),
            )

        # Check 6: Metric & Quantifiable Achievement Detection
        has_metrics = bool(
            re.search(r"\b(?:\d+[%kKmMbB]?|\$\d+|\d+\+)\b", resume.raw_text)
        )
        if has_metrics:
            checks.append(
                ATSCheck(
                    passed=True,
                    category="Impact",
                    rule_name="Quantified Achievements",
                    severity=SeverityLevel.HIGH,
                ),
            )
        else:
            checks.append(
                ATSCheck(
                    passed=False,
                    category="Impact",
                    rule_name="Quantified Achievements",
                    issue="Very few or no numbers, percentages, or metrics were detected in your bullet points.",
                    suggestion="Quantify your impact with measurable outcomes (e.g. 'improved latency by 35%', 'managed $50K budget').",
                    severity=SeverityLevel.HIGH,
                ),
            )

        # Check 7: Passive / Weak Phrases
        detected_weak = [
            phrase for phrase in WEAK_PHRASES if phrase in resume.raw_text.lower()
        ]
        if not detected_weak:
            checks.append(
                ATSCheck(
                    passed=True,
                    category="Style",
                    rule_name="Action-Oriented Language",
                    severity=SeverityLevel.MEDIUM,
                ),
            )
        else:
            checks.append(
                ATSCheck(
                    passed=False,
                    category="Style",
                    rule_name="Action-Oriented Language",
                    issue=f"Found passive phrases: {', '.join(detected_weak[:3])}.",
                    suggestion="Replace passive responsibility statements with strong, active verbs (e.g. 'Led', 'Engineered', 'Optimized').",
                    severity=SeverityLevel.MEDIUM,
                ),
            )

        # Check 8: Overused Buzzwords & Clichés
        detected_buzzwords = [
            word for word in BUZZWORDS if word in resume.raw_text.lower()
        ]
        if not detected_buzzwords:
            checks.append(
                ATSCheck(
                    passed=True,
                    category="Style",
                    rule_name="Avoid Overused Buzzwords",
                    severity=SeverityLevel.LOW,
                ),
            )
        else:
            checks.append(
                ATSCheck(
                    passed=False,
                    category="Style",
                    rule_name="Avoid Overused Buzzwords",
                    issue=f"Found overused buzzwords: {', '.join(detected_buzzwords[:3])}.",
                    suggestion="Replace subjective clichés with concrete examples and quantifiable achievements.",
                    severity=SeverityLevel.LOW,
                ),
            )

        return checks
