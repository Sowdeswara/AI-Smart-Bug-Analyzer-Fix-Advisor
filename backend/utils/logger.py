"""
logger.py

Centralized logging configuration for the AI Smart Bug Analyzer backend.

Any module that needs logging should call `get_logger(__name__)` rather than
configuring its own handlers. This guarantees a consistent log format across
the whole application and makes the log level configurable via the
`LOG_LEVEL` environment variable (see config.py).
"""

import logging
import sys

from config import settings

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_configured = False


def _configure_root_logger() -> None:
    """
    Configure the root logger exactly once for the whole application.

    Uses a single StreamHandler writing to stdout so logs are easy to
    capture in both local development and containerized environments.
    """
    global _configured
    if _configured:
        return

    root_logger = logging.getLogger()
    root_logger.setLevel(settings.LOG_LEVEL.upper())

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT))

    # Avoid duplicate handlers if this module is imported multiple times.
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """
    Return a configured logger for the given module name.

    Example:
        logger = get_logger(__name__)
        logger.info("Something happened")
    """
    _configure_root_logger()
    return logging.getLogger(name)
