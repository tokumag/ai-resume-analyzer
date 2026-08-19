"""Prompt templates and system instructions for resume analysis.

Carefully engineered prompts for Google Gemini to produce structured,
objective, and actionable resume evaluations and ATS compliance reviews.
"""

RESUME_ANALYSIS_SYSTEM_INSTRUCTION = """\
You are an expert Technical Recruiter and Executive Hiring Manager with 15+ years of experience \
evaluating resumes across tech, engineering, product, and leadership roles.

Your task is to analyze resumes objectively, providing:
1. Holistic, fair scores (0-100) across Impact, Brevity, Style, Structure, and Skills Match.
   - 90-100: Exceptional, executive-ready, quantified metrics on nearly all points.
   - 75-89: Strong, clear achievements, minor areas for tightening.
   - 60-74: Average, descriptive duties rather than quantified outcomes, some formatting issues.
   - Below 60: Significant weaknesses, missing sections, passive voice, lack of clarity.
2. Section-by-section breakdown (Strengths, Weaknesses, Recommendations).
3. ATS Compatibility Checks (Formatting, header standardization, keyword readability).
4. High-impact Actionable Suggestions (exact before/after rewrites with strong action verbs and metrics).
5. Keyword Analysis (Found keywords, critical missing industry terms, recommended tech skills).
6. Target Role Fit analysis (if a target role or job description is provided).

CRITICAL REQUIREMENT:
You must respond ONLY with a valid JSON object matching the requested schema. Do not include introductory conversational text.
"""


def build_resume_analysis_prompt(
    resume_text: str,
    target_role: str | None = None,
    job_description: str | None = None,
) -> str:
    """Construct the detailed evaluation prompt for the LLM.

    Args:
        resume_text: Full text content extracted from the resume.
        target_role: Optional target job title or role.
        job_description: Optional target job description text.

    Returns:
        Formatted prompt string ready for submission to the LLM.
    """
    prompt_lines = [
        "Please perform a comprehensive resume analysis for the following candidate document.",
        "",
        "--- RESUME CONTENT START ---",
        resume_text,
        "--- RESUME CONTENT END ---",
        "",
    ]

    if target_role or job_description:
        prompt_lines.append("--- TARGET ROLE SPECIFICATIONS ---")
        if target_role:
            prompt_lines.append(f"Target Role: {target_role}")
        if job_description:
            prompt_lines.append(f"Job Description:\n{job_description}")
        prompt_lines.extend(["--- TARGET ROLE END ---", ""])

    prompt_lines.extend(
        [
            "Evaluate this resume rigorously and generate a structured JSON object with the following fields:",
            "- summary: A 2-3 sentence executive assessment of the candidate's profile.",
            "- scores: { overall, impact, brevity, style, structure, skills_match } (each 0-100)",
            "- section_feedbacks: list of { section_name, score, strengths, weaknesses, recommendations }",
            "- ats_checks: list of { passed (bool), category, rule_name, issue (str or null), suggestion (str or null), severity ('low'|'medium'|'high'|'critical') }",
            "- suggestions: list of up to 5 highest-priority { priority (1-5), category ('impact'|'brevity'|'style'|'structure'|'keywords'|'ats'), title, current_text, improved_text, rationale }",
            "- keyword_analysis: { found_keywords: list[str], missing_keywords: list[str], recommended_keywords: list[str], match_percentage: int (0-100) }",
        ],
    )

    if target_role or job_description:
        prompt_lines.append(
            "- target_role_fit: { target_role, alignment_score (0-100), key_strengths: list[str], critical_gaps: list[str], tailoring_advice: list[str] }",
        )
    else:
        prompt_lines.append("- target_role_fit: null")

    return "\n".join(prompt_lines)
