"""Structured logging configuration.

Sets up JSON-structured logging for production and human-readable logging
for development. Structured logs are essential for production systems because
they can be parsed by log aggregation tools (ELK, Datadog, CloudWatch).

Why structured logging:
- Machine-parseable: grep, jq, and log aggregators can filter by fields
- Correlation IDs: trace a request across all log lines
- Consistency: every log line has the same format
- Context: attach request metadata (user, file size, etc.) to every log line
"""

import logging
import sys
from typing import Any

LOG_FORMAT_DEV = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
LOG_FORMAT_PROD = (
    '{"timestamp":"%(asctime)s","level":"%(levelname)s",'
    '"logger":"%(name)s","message":"%(message)s"}'
)


def setup_logging(log_level: str = "INFO", *, is_development: bool = True) -> None:
    """Configure application-wide logging.

    Args:
        log_level: The minimum log level to capture (DEBUG, INFO, etc.).
        is_development: If True, uses human-readable format. If False,
            uses JSON format for log aggregation tools.
    """
    log_format = LOG_FORMAT_DEV if is_development else LOG_FORMAT_PROD

    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format=log_format,
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )

    # Suppress noisy third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)


def get_logger(name: str, **context: Any) -> logging.Logger:  # noqa: ANN401
    """Get a logger instance with optional context.

    Usage:
        logger = get_logger(__name__)
        logger.info("Processing resume", extra={"file_size": 1024})

    Args:
        name: Logger name, typically __name__ of the calling module.
        **context: Additional context to attach to the logger.

    Returns:
        Configured logger instance.
    """
    logger = logging.getLogger(name)
    if context:
        old_factory = logging.getLogRecordFactory()

        def record_factory(*args: Any, **kwargs: Any) -> logging.LogRecord:  # noqa: ANN401
            record = old_factory(*args, **kwargs)
            for key, value in context.items():
                setattr(record, key, value)
            return record

        logging.setLogRecordFactory(record_factory)
    return logger
