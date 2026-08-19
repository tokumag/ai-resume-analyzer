"""Custom exception hierarchy for the application.

Why a custom exception hierarchy instead of using built-in exceptions:
- Specific error types enable specific error handling (catch FileParsingError
  separately from LLMError)
- Custom exceptions carry domain-specific context (file name, error details)
- API error handlers can map exception types to HTTP status codes cleanly
- Makes the codebase self-documenting: seeing 'raise FileParsingError'
  tells you exactly what went wrong without reading the message
"""


class ResumeAnalyzerError(Exception):
    """Base exception for all application errors.

    All custom exceptions inherit from this, so you can catch
    ResumeAnalyzerError to handle any application-specific error.
    """

    def __init__(self, message: str, detail: str | None = None) -> None:
        """Initialize the exception.

        Args:
            message: Human-readable error description.
            detail: Optional technical detail for logging (not shown to users).
        """
        super().__init__(message)
        self.message = message
        self.detail = detail


class FileParsingError(ResumeAnalyzerError):
    """Raised when a file cannot be parsed (corrupted, wrong format, etc.)."""


class EmptyDocumentError(ResumeAnalyzerError):
    """Raised when a document contains no extractable text."""


class FileTooLargeError(ResumeAnalyzerError):
    """Raised when an uploaded file exceeds the size limit."""


class UnsupportedFileTypeError(ResumeAnalyzerError):
    """Raised when the uploaded file type is not supported."""


class LLMError(ResumeAnalyzerError):
    """Base exception for LLM-related errors."""


class LLMConnectionError(LLMError):
    """Raised when the LLM API is unreachable."""


class LLMResponseError(LLMError):
    """Raised when the LLM returns an unparseable or invalid response."""


class LLMRateLimitError(LLMError):
    """Raised when the LLM API rate limit is exceeded."""
