"""Unit tests for application configuration management."""

import pytest
from pydantic import ValidationError

from resume_analyzer.core.config import Settings, get_settings


def test_default_settings() -> None:
    """Test default values of application settings."""
    settings = Settings()
    assert settings.app_env == "development"
    assert settings.app_port == 8000
    assert settings.app_host == "0.0.0.0"  # noqa: S104
    assert settings.app_log_level == "INFO"
    assert settings.gemini_model == "gemini-3.5-flash"
    assert settings.max_file_size_mb == 10
    assert settings.max_file_size_bytes == 10 * 1024 * 1024
    assert settings.is_development is True


def test_custom_settings() -> None:
    """Test custom configuration override."""
    settings = Settings(
        app_env="production",
        app_log_level="DEBUG",
        max_file_size_mb=25,
        gemini_api_key="secret-test-key",
    )
    assert settings.app_env == "production"
    assert settings.app_log_level == "DEBUG"
    assert settings.max_file_size_bytes == 25 * 1024 * 1024
    assert settings.is_development is False
    assert settings.gemini_api_key == "secret-test-key"


def test_invalid_log_level() -> None:
    """Test that invalid log levels raise a ValidationError."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(app_log_level="INVALID_LEVEL")
    assert "Invalid log level" in str(exc_info.value)


def test_invalid_port_range() -> None:
    """Test port boundaries."""
    with pytest.raises(ValidationError):
        Settings(app_port=70000)

    with pytest.raises(ValidationError):
        Settings(app_port=0)


def test_get_settings_factory() -> None:
    """Test get_settings returns a valid Settings instance."""
    settings = get_settings()
    assert isinstance(settings, Settings)
