"""Application configuration management.

Uses Pydantic Settings to load configuration from environment variables
with validation, type coercion, and sensible defaults.

Why Pydantic Settings instead of raw os.getenv():
- Type validation: catches "abc" for an integer port at startup, not at runtime
- Default values with clear documentation
- Immutable after creation (frozen=True) — prevents accidental mutation
- .env file support built-in
- Single source of truth for all configuration
"""

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables.

    Attributes:
        app_env: Deployment environment (development, staging, production).
        app_host: Host to bind the server to.
        app_port: Port to bind the server to.
        app_log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        gemini_api_key: Google Gemini API key for LLM requests.
        gemini_model: Gemini model identifier to use.
        max_file_size_mb: Maximum allowed upload file size in megabytes.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        frozen=True,
    )

    # --- Application ---
    app_env: str = Field(default="development", description="Deployment environment")
    app_host: str = Field(default="0.0.0.0", description="Server host")  # noqa: S104
    app_port: int = Field(default=8000, ge=1, le=65535, description="Server port")
    app_log_level: str = Field(default="INFO", description="Logging level")

    # --- LLM Provider ---
    gemini_api_key: str = Field(
        default="",
        description="Google Gemini API key",
    )
    gemini_model: str = Field(
        default="gemini-3.5-flash",
        description="Gemini model identifier",
    )

    # --- File Upload ---
    max_file_size_mb: int = Field(
        default=10,
        ge=1,
        le=50,
        description="Maximum upload file size in MB",
    )

    @field_validator("app_log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Ensure the log level is a valid Python logging level."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = v.upper()
        if upper not in valid_levels:
            msg = f"Invalid log level: {v}. Must be one of {valid_levels}"
            raise ValueError(msg)
        return upper

    @property
    def max_file_size_bytes(self) -> int:
        """Return the maximum file size in bytes."""
        return self.max_file_size_mb * 1024 * 1024

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.app_env == "development"


def get_settings() -> Settings:
    """Create and return application settings.

    This is a factory function rather than a module-level singleton so that:
    1. Tests can create Settings with different values
    2. The .env file is read at call time, not import time
    3. Validation errors surface at startup, not at import

    Returns:
        Configured Settings instance.
    """
    return Settings()
