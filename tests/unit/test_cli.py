"""Unit tests for the Resume Analyzer CLI interface."""

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from resume_analyzer.cli import (
    create_cli_parser,
    main,
    run_analyze,
    run_parse,
    run_serve,
)
from tests.fixtures.sample_resumes import (
    MOCK_ANALYSIS_RESULT,
    SAMPLE_RESUME_TEXT,
    create_mock_pdf_bytes,
)


def test_cli_parser_subcommands() -> None:
    """Test CLI argument parsing for analyze, parse, and serve subcommands."""
    parser = create_cli_parser()

    # Analyze args
    args_analyze = parser.parse_args(
        ["analyze", "test.pdf", "--role", "Engineer", "--job-desc", "Python required"]
    )
    assert args_analyze.command == "analyze"
    assert args_analyze.file == "test.pdf"
    assert args_analyze.role == "Engineer"
    assert args_analyze.job_desc == "Python required"

    # Parse args
    args_parse = parser.parse_args(["parse", "doc.pdf", "-o", "out.json"])
    assert args_parse.command == "parse"
    assert args_parse.file == "doc.pdf"
    assert args_parse.output == "out.json"

    # Serve args
    args_serve = parser.parse_args(["serve", "--port", "9000", "--reload"])
    assert args_serve.command == "serve"
    assert args_serve.port == 9000
    assert args_serve.reload is True


def test_cli_main_help_and_empty() -> None:
    """Test main entry point when no command is specified."""
    assert main([]) == 0


@pytest.mark.asyncio
async def test_cli_parse_non_existent_file() -> None:
    """Test CLI parse fails cleanly when file does not exist."""
    parser = create_cli_parser()
    args = parser.parse_args(["parse", "non_existent_file.pdf"])
    ret = await run_parse(args)
    assert ret == 1


@pytest.mark.asyncio
async def test_cli_parse_success(tmp_path: Path) -> None:
    """Test CLI parse command with valid PDF file."""
    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)
    pdf_file = tmp_path / "resume.pdf"
    pdf_file.write_bytes(pdf_bytes)
    out_file = tmp_path / "parsed.json"

    parser = create_cli_parser()
    args = parser.parse_args(["parse", str(pdf_file), "--output", str(out_file)])
    ret = await run_parse(args)

    assert ret == 0
    assert out_file.exists()


@pytest.mark.asyncio
async def test_cli_analyze_success(tmp_path: Path) -> None:
    """Test CLI analyze command with mocked analysis service."""
    pdf_bytes = create_mock_pdf_bytes(SAMPLE_RESUME_TEXT)
    pdf_file = tmp_path / "resume_to_analyze.pdf"
    pdf_file.write_bytes(pdf_bytes)
    out_file = tmp_path / "report.json"

    parser = create_cli_parser()
    args = parser.parse_args(
        [
            "analyze",
            str(pdf_file),
            "--role",
            "Senior Backend Engineer",
            "--output",
            str(out_file),
        ]
    )

    with patch(
        "resume_analyzer.services.analyzer.ResumeAnalysisService.analyze_document",
        new_callable=AsyncMock,
    ) as mock_analyze:
        mock_analyze.return_value = MOCK_ANALYSIS_RESULT
        ret = await run_analyze(args)

    assert ret == 0
    assert out_file.exists()


@pytest.mark.asyncio
async def test_cli_analyze_non_existent_file() -> None:
    """Test CLI analyze fails cleanly when file is missing."""
    parser = create_cli_parser()
    args = parser.parse_args(["analyze", "missing_resume.pdf"])
    ret = await run_analyze(args)
    assert ret == 1


def test_cli_serve_invocation() -> None:
    """Test CLI serve command executes uvicorn.run."""
    parser = create_cli_parser()
    args = parser.parse_args(["serve", "--host", "127.0.0.1", "--port", "8000"])

    with patch("uvicorn.run") as mock_uvicorn:
        ret = run_serve(args)
        assert ret == 0
        mock_uvicorn.assert_called_once()
