"""Unit tests for exception hierarchy and error handling."""

from resume_analyzer.core.exceptions import (
    EmptyDocumentError,
    FileParsingError,
    FileTooLargeError,
    LLMConnectionError,
    LLMError,
    LLMRateLimitError,
    LLMResponseError,
    ResumeAnalyzerError,
    UnsupportedFileTypeError,
)


def test_exception_inheritance() -> None:
    """Test that all custom exceptions inherit from ResumeAnalyzerError."""
    assert issubclass(FileParsingError, ResumeAnalyzerError)
    assert issubclass(EmptyDocumentError, ResumeAnalyzerError)
    assert issubclass(FileTooLargeError, ResumeAnalyzerError)
    assert issubclass(UnsupportedFileTypeError, ResumeAnalyzerError)
    assert issubclass(LLMError, ResumeAnalyzerError)
    assert issubclass(LLMConnectionError, LLMError)
    assert issubclass(LLMRateLimitError, LLMError)
    assert issubclass(LLMResponseError, LLMError)


def test_exception_attributes() -> None:
    """Test message and detail fields on exceptions."""
    exc = FileParsingError("Corrupt stream", detail="EOF reached prematurely")
    assert exc.message == "Corrupt stream"
    assert exc.detail == "EOF reached prematurely"
    assert str(exc) == "Corrupt stream"
