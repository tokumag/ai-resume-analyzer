"""Health check endpoint routes.

Provides basic liveness and readiness monitoring endpoints for load balancers
and container orchestrators.
"""

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends

from resume_analyzer import __version__
from resume_analyzer.api.dependencies import provide_settings
from resume_analyzer.core.config import Settings

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    summary="Health Check",
    description="Returns the service health status, runtime environment, and active Gemini model configuration.",
)
async def health_check(
    settings: Annotated[Settings, Depends(provide_settings)],
) -> dict[str, Any]:
    """Return health check metadata and status."""
    return {
        "status": "healthy",
        "version": __version__,
        "environment": settings.app_env,
        "model": settings.gemini_model,
        "timestamp": datetime.now(UTC).isoformat(),
    }
