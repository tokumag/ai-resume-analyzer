"""Shared test configuration and fixtures.

Fixtures defined here are automatically available to all test files
without explicit imports — pytest discovers conftest.py by convention.
"""

import pytest

from resume_analyzer.core.config import Settings


@pytest.fixture
def test_settings() -> Settings:
    """Create test settings with safe defaults.

    Uses a dummy API key and test-specific configuration
    so tests never accidentally call real APIs or use
    production settings.
    """
    return Settings(
        app_env="testing",
        app_log_level="DEBUG",
        gemini_api_key="test-dummy-key-not-real",
        gemini_model="gemini-2.0-flash",
        max_file_size_mb=5,
    )
