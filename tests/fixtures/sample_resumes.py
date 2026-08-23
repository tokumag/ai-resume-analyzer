"""Sample resume texts, mock LLM data, and synthetic PDF helpers for testing."""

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
from resume_analyzer.models.cover_letter import (
    CoverLetterResponse,
    CoverLetterTone,
)

SAMPLE_RESUME_TEXT = """
Alex Mercer
alex.mercer@example.com | (555) 234-5678 | San Francisco, CA
https://linkedin.com/in/alexmercer | https://github.com/alexmercer

Professional Summary
Experienced Software Engineer with 6+ years specializing in Python, FastAPI, distributed systems, and cloud infrastructure.

Work Experience
Senior Backend Engineer | CloudScale Inc. | 2021 - Present
• Architected event-driven microservices processing 50M+ requests/day, reducing p99 latency by 35%.
• Spearheaded migration from legacy monolith to Kubernetes, cutting AWS infrastructure costs by $120K annually.
• Mentored 5 junior engineers and instituted automated CI/CD pipelines with 95% test coverage.

Software Engineer | NextGen Data | 2018 - 2021
• Developed REST APIs in Python/FastAPI serving 1M+ active monthly users.
• Optimized PostgreSQL database queries, improving dashboard load times by 40%.
• Built automated data pipelines in Kafka and Docker.

Education
University of California, Berkeley
Bachelor of Science in Computer Science | 2014 - 2018
GPA: 3.8 / 4.0 | Dean's Honor List

Technical Skills
Languages: Python, Go, TypeScript, SQL, Bash
Frameworks: FastAPI, Flask, Django, React
Cloud & DevOps: AWS, Docker, Kubernetes, Terraform, GitHub Actions, CI/CD
Databases: PostgreSQL, Redis, MongoDB
"""

MOCK_ANALYSIS_RESULT = AnalysisResult(
    id="test-analysis-id-1234",
    timestamp="2026-08-19T10:00:00+00:00",
    filename="test_resume.pdf",
    summary="Strong technical profile with excellent demonstrated impact and clear quantifiable achievements.",
    scores=ScoreBreakdown(
        overall=88,
        impact=90,
        brevity=85,
        style=92,
        structure=88,
        skills_match=85,
    ),
    section_feedbacks=[
        SectionFeedback(
            section_name="Work Experience",
            score=90,
            strengths=[
                "Strong quantifiable metrics (50M+ requests, $120K cost reduction)."
            ],
            weaknesses=[
                "Could highlight system architecture trade-offs more explicitly."
            ],
            recommendations=[
                "Add brief context on team size or cross-functional leadership."
            ],
        ),
    ],
    ats_checks=[
        ATSCheck(
            passed=True,
            category="Formatting",
            rule_name="Standard Section Headers",
            severity=SeverityLevel.HIGH,
        ),
    ],
    suggestions=[
        ActionableSuggestion(
            priority=1,
            category=SuggestionCategory.IMPACT,
            title="Expand on Kafka pipeline scale",
            current_text="Built automated data pipelines in Kafka and Docker.",
            improved_text="Architected Kafka streaming pipeline processing 10M events daily with zero data loss.",
            rationale="Quantifying scale demonstrates engineering rigor.",
        ),
    ],
    keyword_analysis=KeywordAnalysis(
        found_keywords=[
            "Python",
            "FastAPI",
            "Kubernetes",
            "Docker",
            "PostgreSQL",
            "AWS",
        ],
        missing_keywords=["gRPC", "GraphQL", "DynamoDB"],
        recommended_keywords=["Terraform", "Prometheus", "OpenTelemetry"],
        match_percentage=85,
    ),
    target_role_fit=TargetRoleFit(
        target_role="Senior Backend Engineer",
        alignment_score=90,
        key_strengths=["Extensive FastAPI and distributed systems experience"],
        critical_gaps=["No explicit mention of distributed tracing"],
        tailoring_advice=["Emphasize microservices monitoring tooling"],
    ),
)


def create_mock_pdf_bytes(text: str = SAMPLE_RESUME_TEXT) -> bytes:
    """Generate a valid in-memory PDF binary containing the specified text."""
    # 1. Try PyMuPDF if available
    try:
        import fitz  # type: ignore[import-untyped,import-not-found]

        doc = fitz.open()
        page = doc.new_page()
        rect = fitz.Rect(50, 50, 550, 750)
        page.insert_textbox(rect, text, fontsize=10)
        pdf_bytes = doc.tobytes()
        doc.close()
        return pdf_bytes
    except ImportError:
        pass

    # 2. Try pypdf
    try:
        return _build_synthetic_pdf_bytes(text)
    except Exception:
        return _build_synthetic_pdf_bytes(text)


def _build_synthetic_pdf_bytes(text: str) -> bytes:
    """Construct a clean, valid PDF byte stream with text object."""
    # Escape special characters for PDF text
    escaped_lines = []
    for line in text.split("\n"):
        clean_line = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        escaped_lines.append(f"({clean_line}) Tj T*")
    stream_content = "\n".join(escaped_lines)

    stream_bytes = f"BT\n/F1 10 Tf\n12 TL\n50 750 Td\n{stream_content}\nET".encode(
        "latin1", errors="replace"
    )
    stream_len = len(stream_bytes)

    return (
        b"%PDF-1.4\n"
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n"
        b"4 0 obj\n<< /Length "
        + str(stream_len).encode()
        + b" >>\nstream\n"
        + stream_bytes
        + b"\nendstream\nendobj\n"
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
        b"xref\n0 6\n0000000000 65535 f \n"
        b"0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"0000000115 00000 n \n"
        b"0000000244 00000 n \n"
        b"0000000350 00000 n \n"
        b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n430\n%%EOF"
    )


MOCK_COVER_LETTER_RESPONSE = CoverLetterResponse(
    id="test-cl-id-1234",
    timestamp="2026-08-19T10:00:00+00:00",
    target_role="Senior Backend Engineer",
    company_name="Acme Corp",
    tone=CoverLetterTone.PROFESSIONAL,
    cover_letter_markdown=(
        "Dear Hiring Team,\n\n"
        "I am writing to express my enthusiasm for the Senior Backend Engineer role at Acme Corp. "
        "With over 6 years of experience building resilient microservices in Python, FastAPI, and Docker, "
        "I have architected distributed systems processing 50M+ daily events while optimizing infrastructure costs.\n\n"
        "I look forward to discussing how my experience can contribute to Acme Corp's high-scale initiatives.\n\n"
        "Sincerely,\nAlex Mercer"
    ),
    word_count=72,
    key_highlights=[
        "Architected event-driven microservices processing 50M+ requests/day",
        "Cut AWS cloud infrastructure costs by $120K annually",
    ],
)
