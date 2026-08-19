"""API Middleware and Global Exception Handlers.

Provides:
1. Request timing metrics (X-Process-Time)
2. Distributed tracing request identifiers (X-Request-ID)
3. Standardized domain exception handling and HTTP status code mappings
"""

import logging
import time
from uuid import uuid4

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from resume_analyzer.core.exceptions import (
    EmptyDocumentError,
    FileParsingError,
    FileTooLargeError,
    LLMConnectionError,
    LLMRateLimitError,
    LLMResponseError,
    ResumeAnalyzerError,
    UnsupportedFileTypeError,
)

logger = logging.getLogger(__name__)


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Middleware to inject X-Request-ID and calculate X-Process-Time."""

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        """Process request with timing and trace identifier."""
        request_id = request.headers.get("X-Request-ID", str(uuid4()))
        request.state.request_id = request_id

        start_time = time.perf_counter()
        response = await call_next(request)
        process_time = time.perf_counter() - start_time

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{process_time:.4f}s"
        return response


def create_error_response(
    status_code: int,
    code: str,
    message: str,
    detail: str | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Helper to build standardized API error responses."""
    content = {
        "error": {
            "code": code,
            "message": message,
        },
    }
    if detail:
        content["error"]["detail"] = detail
    return JSONResponse(status_code=status_code, content=content, headers=headers)


def register_exception_handlers(app: FastAPI) -> None:
    """Register custom exception handlers on the FastAPI application instance."""

    @app.exception_handler(EmptyDocumentError)
    async def empty_document_handler(
        request: Request, exc: EmptyDocumentError
    ) -> JSONResponse:
        logger.warning("EmptyDocumentError on %s: %s", request.url.path, exc.message)
        return create_error_response(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="EMPTY_DOCUMENT",
            message=exc.message,
            detail=exc.detail,
        )

    @app.exception_handler(FileTooLargeError)
    async def file_too_large_handler(
        request: Request, exc: FileTooLargeError
    ) -> JSONResponse:
        logger.warning("FileTooLargeError on %s: %s", request.url.path, exc.message)
        return create_error_response(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            code="FILE_TOO_LARGE",
            message=exc.message,
            detail=exc.detail,
        )

    @app.exception_handler(UnsupportedFileTypeError)
    async def unsupported_file_type_handler(
        request: Request, exc: UnsupportedFileTypeError
    ) -> JSONResponse:
        logger.warning(
            "UnsupportedFileTypeError on %s: %s", request.url.path, exc.message
        )
        return create_error_response(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            code="UNSUPPORTED_FILE_TYPE",
            message=exc.message,
            detail=exc.detail,
        )

    @app.exception_handler(FileParsingError)
    async def file_parsing_handler(
        request: Request, exc: FileParsingError
    ) -> JSONResponse:
        logger.error("FileParsingError on %s: %s", request.url.path, exc.message)
        return create_error_response(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="FILE_PARSING_ERROR",
            message=exc.message,
            detail=exc.detail,
        )

    @app.exception_handler(LLMRateLimitError)
    async def llm_rate_limit_handler(
        request: Request, exc: LLMRateLimitError
    ) -> JSONResponse:
        logger.warning("LLMRateLimitError on %s: %s", request.url.path, exc.message)
        return create_error_response(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="LLM_RATE_LIMIT",
            message=exc.message,
            detail=exc.detail,
            headers={"Retry-After": "5"},
        )

    @app.exception_handler(LLMConnectionError)
    async def llm_connection_handler(
        request: Request, exc: LLMConnectionError
    ) -> JSONResponse:
        logger.error("LLMConnectionError on %s: %s", request.url.path, exc.message)
        return create_error_response(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="LLM_SERVICE_UNAVAILABLE",
            message=exc.message,
            detail=exc.detail,
        )

    @app.exception_handler(LLMResponseError)
    async def llm_response_handler(
        request: Request, exc: LLMResponseError
    ) -> JSONResponse:
        logger.error("LLMResponseError on %s: %s", request.url.path, exc.message)
        return create_error_response(
            status_code=status.HTTP_502_BAD_GATEWAY,
            code="LLM_RESPONSE_ERROR",
            message=exc.message,
            detail=exc.detail,
        )

    @app.exception_handler(ResumeAnalyzerError)
    async def base_resume_analyzer_handler(
        request: Request, exc: ResumeAnalyzerError
    ) -> JSONResponse:
        logger.error("ResumeAnalyzerError on %s: %s", request.url.path, exc.message)
        return create_error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="APPLICATION_ERROR",
            message=exc.message,
            detail=exc.detail,
        )
