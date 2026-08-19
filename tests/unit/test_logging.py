"""Unit tests for logging configuration and contextual loggers."""

import logging

from resume_analyzer.core.logging import get_logger, setup_logging


def test_setup_logging_dev() -> None:
    """Test setup_logging in development mode."""
    setup_logging(log_level="DEBUG", is_development=True)
    root_logger = logging.getLogger()
    assert root_logger.level == logging.DEBUG


def test_setup_logging_prod() -> None:
    """Test setup_logging in production mode."""
    setup_logging(log_level="WARNING", is_development=False)
    root_logger = logging.getLogger()
    assert root_logger.level == logging.WARNING


def test_get_logger_with_context() -> None:
    """Test contextual logger creation and factory invocation."""
    logger = get_logger(
        "test.context.logger", request_id="req-12345", user_id="user-999"
    )
    assert logger.name == "test.context.logger"

    # Emit a test log to trigger custom factory record enrichment
    logger.info("Contextual message test")
