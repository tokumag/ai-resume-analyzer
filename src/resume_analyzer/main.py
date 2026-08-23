"""FastAPI application entry point.

Creates and configures the FastAPI application instance with routes,
middleware, exception handlers, static dashboard files, and CORS support.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from resume_analyzer import __version__
from resume_analyzer.api.middleware import (
    RequestContextMiddleware,
    register_exception_handlers,
)
from resume_analyzer.api.routes import (
    analyzer_router,
    comparison_router,
    cover_letter_router,
    health_router,
    reporter_router,
)
from resume_analyzer.core.config import Settings, get_settings
from resume_analyzer.core.logging import setup_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory for the FastAPI app.

    Why a factory function instead of a module-level `app = FastAPI()`?
    - Tests can create apps with different configurations
    - Avoids import side effects (logging setup, etc.)
    - Explicit dependency injection of settings

    Args:
        settings: Application settings. If None, loads from environment.

    Returns:
        Configured FastAPI application instance.
    """
    if settings is None:
        settings = get_settings()

    setup_logging(
        log_level=settings.app_log_level,
        is_development=settings.is_development,
    )

    app = FastAPI(
        title="AI Resume Analyzer",
        description=(
            "AI-powered resume analysis API that provides structured feedback, "
            "ATS compatibility checks, and actionable improvement suggestions using Google Gemini."
        ),
        version=__version__,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # 1. CORS Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 2. Custom Context & Timing Middleware
    app.add_middleware(RequestContextMiddleware)

    # 3. Domain Exception Handlers
    register_exception_handlers(app)

    # 4. Route Registration
    # Root level health check (/health) and versioned (/api/v1/...)
    app.include_router(health_router)
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(analyzer_router)
    app.include_router(comparison_router)
    app.include_router(cover_letter_router)
    app.include_router(reporter_router)

    # 5. Static Web Dashboard Mount & Root Route
    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=static_dir), name="static")

        @app.get("/", include_in_schema=False)
        async def serve_index() -> FileResponse:
            """Serve the web dashboard single-page application."""
            return FileResponse(static_dir / "index.html")

    return app


# Default app instance for uvicorn
app = create_app()
