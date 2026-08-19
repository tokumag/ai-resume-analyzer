"""Command Line Interface (CLI) for AI Resume Analyzer.

Provides terminal commands for resume parsing, AI evaluation, and server execution.
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from resume_analyzer.core.config import get_settings
from resume_analyzer.services.analyzer import ResumeAnalysisService
from resume_analyzer.services.llm.gemini import GeminiClient
from resume_analyzer.services.parser import PDFParserService

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def create_cli_parser() -> argparse.ArgumentParser:
    """Construct command-line argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        prog="resume-analyzer",
        description="AI Resume Analyzer - Intelligent ATS Scoring & Optimization CLI",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Command: analyze
    analyze_parser = subparsers.add_parser(
        "analyze",
        help="Analyze a PDF or image resume against ATS rules and LLM scoring rubric",
    )
    analyze_parser.add_argument(
        "file",
        type=str,
        help="Path to the PDF or image resume file (.pdf, .png, .jpg, .jpeg, .webp)",
    )
    analyze_parser.add_argument(
        "--role",
        type=str,
        default=None,
        help="Target job title (e.g. 'Senior Backend Engineer')",
    )
    analyze_parser.add_argument(
        "--job-desc",
        type=str,
        default=None,
        help="Job description or requirements text",
    )
    analyze_parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=None,
        help="Save raw analysis result JSON to output file",
    )

    # Command: parse
    parse_parser = subparsers.add_parser(
        "parse",
        help="Extract structured text, contact info, and sections from PDF or image",
    )
    parse_parser.add_argument(
        "file",
        type=str,
        help="Path to the PDF or image resume file (.pdf, .png, .jpg, .jpeg, .webp)",
    )
    parse_parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=None,
        help="Save parsed resume JSON to output file",
    )

    # Command: serve
    serve_parser = subparsers.add_parser(
        "serve",
        help="Launch the FastAPI web application and dashboard server",
    )
    serve_parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Server host bind address (default: 127.0.0.1)",
    )
    serve_parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Server port (default: 8000)",
    )
    serve_parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development",
    )

    return parser


async def run_analyze(args: argparse.Namespace) -> int:
    """Execute resume analysis workflow."""
    file_path = Path(args.file)
    if not file_path.exists():
        sys.stderr.write(f"Error: File not found: {file_path}\n")
        return 1

    content = file_path.read_bytes()
    settings = get_settings()
    llm_client = GeminiClient(settings=settings)
    parser_service = PDFParserService(settings=settings, llm=llm_client)
    analyzer_service = ResumeAnalysisService(
        parser_service=parser_service,
        llm_client=llm_client,
    )

    sys.stdout.write(f"🔍 Analyzing resume: {file_path.name}...\n")

    try:
        result = await analyzer_service.analyze_document(
            content=content,
            filename=file_path.name,
            target_role=args.role,
            job_description=args.job_desc,
        )
    except Exception as e:
        sys.stderr.write(f"Analysis error: {e}\n")
        return 1

    # Pretty-print summary to terminal
    sys.stdout.write("\n" + "=" * 60 + "\n")
    sys.stdout.write(f"📊 OVERALL RESUME SCORE: {result.scores.overall}/100\n")
    sys.stdout.write("=" * 60 + "\n")
    sys.stdout.write(f"• Impact & Metrics:      {result.scores.impact}/100\n")
    sys.stdout.write(f"• Brevity & Conciseness: {result.scores.brevity}/100\n")
    sys.stdout.write(f"• Style & Professional:  {result.scores.style}/100\n")
    sys.stdout.write(f"• Structure & Layout:    {result.scores.structure}/100\n")
    sys.stdout.write(f"• Skills Alignment:      {result.scores.skills_match}/100\n")

    sys.stdout.write(f"\n📝 Executive Summary:\n{result.summary}\n")

    passed_count = sum(1 for c in result.ats_checks if c.passed)
    total_count = len(result.ats_checks)
    sys.stdout.write(f"\n🤖 ATS Checks: {passed_count}/{total_count} Passed\n")
    for check in result.ats_checks:
        icon = "[✓]" if check.passed else "[✕]"
        sys.stdout.write(f"  {icon} {check.rule_name} ({check.category})\n")
        if not check.passed and check.issue:
            sys.stdout.write(f"      Issue: {check.issue}\n")

    if result.suggestions:
        sys.stdout.write("\n💡 Top Actionable Suggestions:\n")
        for s in result.suggestions[:3]:
            sys.stdout.write(f"  • [{s.category.value}] {s.title}\n")
            if s.current_text:
                sys.stdout.write(f'    - Original: "{s.current_text}"\n')
            if s.improved_text:
                sys.stdout.write(f'    + Revised:  "{s.improved_text}"\n')

    if result.keyword_analysis.found_keywords:
        kw_sample = ", ".join(result.keyword_analysis.found_keywords[:8])
        sys.stdout.write(
            f"\n🏷️  Found Keywords ({len(result.keyword_analysis.found_keywords)}): {kw_sample}\n"
        )
    if result.keyword_analysis.missing_keywords:
        missing_sample = ", ".join(result.keyword_analysis.missing_keywords[:6])
        sys.stdout.write(f"❌ Missing Keywords: {missing_sample}\n")

    if args.output:
        out_path = Path(args.output)
        out_path.write_text(json.dumps(result.model_dump(), indent=2), encoding="utf-8")
        sys.stdout.write(f"\n💾 Saved full report to: {out_path.resolve()}\n")

    return 0


async def run_parse(args: argparse.Namespace) -> int:
    """Execute raw document parsing workflow."""
    file_path = Path(args.file)
    if not file_path.exists():
        sys.stderr.write(f"Error: File not found: {file_path}\n")
        return 1

    content = file_path.read_bytes()
    settings = get_settings()
    llm_client = GeminiClient(settings=settings)
    parser_service = PDFParserService(settings=settings, llm=llm_client)

    try:
        parsed = await parser_service.parse_document(
            content=content, filename=file_path.name
        )
    except Exception as e:
        sys.stderr.write(f"Parsing error: {e}\n")
        return 1

    sys.stdout.write(f"📄 Parsed Resume: {parsed.metadata.filename}\n")
    sys.stdout.write(f"• Name:    {parsed.contact_info.name or 'Not detected'}\n")
    sys.stdout.write(f"• Email:   {parsed.contact_info.email or 'Not detected'}\n")
    sys.stdout.write(f"• Phone:   {parsed.contact_info.phone or 'Not detected'}\n")
    sys.stdout.write(f"• Pages:   {parsed.metadata.page_count}\n")
    sys.stdout.write(f"• Words:   {parsed.metadata.word_count}\n")
    sys.stdout.write(f"• Sections: {', '.join(parsed.detected_sections)}\n")

    if args.output:
        out_path = Path(args.output)
        out_path.write_text(json.dumps(parsed.model_dump(), indent=2), encoding="utf-8")
        sys.stdout.write(f"\n💾 Saved parsed data to: {out_path.resolve()}\n")

    return 0


def run_serve(args: argparse.Namespace) -> int:
    """Launch the web application server with uvicorn."""
    import uvicorn

    sys.stdout.write(
        f"🚀 Starting AI Resume Analyzer server at http://{args.host}:{args.port}\n"
    )
    uvicorn.run(
        "resume_analyzer.main:create_app",
        factory=True,
        host=args.host,
        port=args.port,
        reload=args.reload,
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    """Main CLI entry point."""
    parser = create_cli_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    if args.command == "analyze":
        return asyncio.run(run_analyze(args))
    if args.command == "parse":
        return asyncio.run(run_parse(args))
    if args.command == "serve":
        return run_serve(args)

    return 0


if __name__ == "__main__":
    sys.exit(main())
