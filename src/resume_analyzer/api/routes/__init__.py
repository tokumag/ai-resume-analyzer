"""API routes package."""

from resume_analyzer.api.routes.analyzer import router as analyzer_router
from resume_analyzer.api.routes.comparison import comparison_router
from resume_analyzer.api.routes.health import router as health_router
from resume_analyzer.api.routes.reporter import reporter_router

__all__ = [
    "analyzer_router",
    "comparison_router",
    "health_router",
    "reporter_router",
]
