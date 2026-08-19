"""Resume Comparison and Candidate Benchmarking Service.

Analyzes multiple resumes concurrently, ranks them based on ATS and job fit rubrics,
and produces comparative candidate evaluations.
"""

import asyncio
import logging

from resume_analyzer.core.config import Settings, get_settings
from resume_analyzer.models.analysis import AnalysisResult
from resume_analyzer.models.comparison import (
    CandidateRank,
    ComparisonResult,
    ScoreDiff,
)
from resume_analyzer.services.analyzer import ResumeAnalysisService

logger = logging.getLogger(__name__)


class ResumeComparisonService:
    """Service for comparing and benchmarking candidate resumes."""

    def __init__(
        self,
        analysis_service: ResumeAnalysisService | None = None,
        settings: Settings | None = None,
    ) -> None:
        """Initialize the comparison service.

        Args:
            analysis_service: Resume analysis service instance.
            settings: Application settings.
        """
        self.settings = settings or get_settings()
        self.analyzer = analysis_service or ResumeAnalysisService(
            settings=self.settings
        )

    async def compare_resumes(
        self,
        files: list[tuple[bytes, str]],
        target_role: str | None = None,
        job_description: str | None = None,
    ) -> ComparisonResult:
        """Analyze multiple resumes in parallel and rank them for a target role.

        Args:
            files: List of (file_bytes, filename) tuples for each candidate resume.
            target_role: Optional target job title.
            job_description: Optional target job description requirements.

        Returns:
            ComparisonResult containing sorted rankings and comparative summary.
        """
        if not files:
            msg = "At least one resume file must be provided for comparison."
            raise ValueError(msg)

        logger.info(
            "Starting comparative evaluation of %d candidate resumes for role: %s",
            len(files),
            target_role or "General",
        )

        # 1. Run all resume analyses concurrently
        tasks = [
            self.analyzer.analyze_document(
                content=content,
                filename=fname,
                target_role=target_role,
                job_description=job_description,
            )
            for content, fname in files
        ]
        results: list[AnalysisResult] = await asyncio.gather(*tasks)

        # 2. Sort results by overall score (descending) then skills match
        sorted_results = sorted(
            results,
            key=lambda r: (
                r.scores.overall,
                r.target_role_fit.alignment_score if r.target_role_fit else 0,
                r.scores.skills_match,
            ),
            reverse=True,
        )

        # 3. Build ranked candidate list
        ranking: list[CandidateRank] = []
        for idx, res in enumerate(sorted_results, start=1):
            strengths = (
                res.target_role_fit.key_strengths[:3]
                if res.target_role_fit
                else [s.title for s in res.suggestions[:2]]
            )
            gaps = (
                res.target_role_fit.critical_gaps[:3]
                if res.target_role_fit
                else [c.issue for c in res.ats_checks if not c.passed and c.issue][:2]
            )
            alignment = (
                res.target_role_fit.alignment_score
                if res.target_role_fit
                else res.scores.skills_match
            )

            ranking.append(
                CandidateRank(
                    rank=idx,
                    filename=res.filename,
                    candidate_name=res.filename.replace(".pdf", "").replace("_", " "),
                    overall_score=res.scores.overall,
                    alignment_score=alignment,
                    top_strengths=strengths,
                    critical_gaps=gaps,
                    analysis_id=res.id,
                ),
            )

        top_candidate = ranking[0].filename if ranking else "None"
        comparative_summary = (
            f"Evaluated {len(files)} candidate resumes against {target_role or 'standard ATS criteria'}. "
            f"Top candidate is {top_candidate} with an overall score of {ranking[0].overall_score}/100 "
            f"and {ranking[0].alignment_score}% role alignment."
        )

        return ComparisonResult(
            target_role=target_role,
            candidate_count=len(files),
            top_ranked_candidate=top_candidate,
            ranking=ranking,
            comparative_summary=comparative_summary,
        )

    def calculate_score_diff(
        self,
        before: AnalysisResult,
        after: AnalysisResult,
    ) -> ScoreDiff:
        """Calculate exact score deltas between an original resume and an updated version."""
        return ScoreDiff(
            overall=after.scores.overall - before.scores.overall,
            impact=after.scores.impact - before.scores.impact,
            brevity=after.scores.brevity - before.scores.brevity,
            style=after.scores.style - before.scores.style,
            structure=after.scores.structure - before.scores.structure,
            skills_match=after.scores.skills_match - before.scores.skills_match,
        )
