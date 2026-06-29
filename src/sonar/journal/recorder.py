"""Structured logging for the Sonar CLI.

Provides a thin configuration layer on top of Python's standard
:mod:`logging` module, enhanced with :pypi:`rich` for colourful,
readable console output and optional rotating file logs for
post-mortem debugging.

Typical usage::

    from sonar.journal.recorder import setup_logging, get_logger

    setup_logging(verbose=True)
    log = get_logger(__name__)
    log.info("Ready to query the API")
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from rich.logging import RichHandler

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
_ROOT_LOGGER_NAME: str = "sonar"
_LOG_FILENAME: str = "sonar.log"
_MAX_LOG_BYTES: int = 1_048_576  # 1 MB
_BACKUP_COUNT: int = 3
_FILE_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def setup_logging(
    verbose: bool = False,
    log_directory: Path | None = None,
) -> logging.Logger:
    """Configure and return the root ``sonar`` logger.

    Parameters
    ----------
    verbose:
        When ``True`` the console handler is set to :data:`~logging.DEBUG`
        and file paths are shown alongside each log record.  Otherwise
        only :data:`~logging.WARNING` and above are printed to the
        console.
    log_directory:
        Optional directory for a rotating log file.  The directory is
        created if it does not already exist.  When omitted, no file
        handler is attached.

    Returns
    -------
    logging.Logger
        The configured ``sonar`` logger instance.
    """
    logger = logging.getLogger(_ROOT_LOGGER_NAME)

    # Prevent duplicate handlers on repeated calls (e.g. in tests).
    if logger.handlers:
        logger.handlers.clear()

    # The root logger level must be at least as permissive as the most
    # permissive handler so that records reach it.
    logger.setLevel(logging.DEBUG)

    # --- Console handler (Rich) -------------------------------------------
    console_level = logging.DEBUG if verbose else logging.WARNING

    console_handler = RichHandler(
        level=console_level,
        show_time=True,
        show_path=verbose,
        rich_tracebacks=True,
        markup=True,
    )
    console_handler.setLevel(console_level)
    logger.addHandler(console_handler)

    # --- File handler (rotating) ------------------------------------------
    if log_directory is not None:
        log_directory = Path(log_directory)
        log_directory.mkdir(parents=True, exist_ok=True)

        file_handler = RotatingFileHandler(
            filename=log_directory / _LOG_FILENAME,
            maxBytes=_MAX_LOG_BYTES,
            backupCount=_BACKUP_COUNT,
            encoding="utf-8",
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(_FILE_FORMAT))
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str = _ROOT_LOGGER_NAME) -> logging.Logger:
    """Return a logger, defaulting to the Sonar root logger.

    Parameters
    ----------
    name:
        Dotted logger name.  Defaults to ``'sonar'``.

    Returns
    -------
    logging.Logger
        The requested logger instance.
    """
    return logging.getLogger(name)
