"""
Logging configuration for the trading bot.
Sets up structured logging to both console and rotating log file.
"""

import logging
import logging.handlers
from pathlib import Path


LOG_DIR = Path(__file__).parent.parent / "logs"
LOG_FILE = LOG_DIR / "app.log"


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """
    Configure logging:
      - Root logger handles everything
      - File handler logs DEBUG+
      - Console handler logs user-selected level
    """
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    # 🔥 Use ROOT logger (important fix)
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)

    # Remove existing handlers (prevents duplicate logs)
    if logger.hasHandlers():
        logger.handlers.clear()

    # ── File handler ─────────────────────────────────────────
    file_formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)

    # ── Console handler ──────────────────────────────────────
    console_formatter = logging.Formatter(
        fmt="%(levelname)-8s %(message)s",
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(console_formatter)

    # Add handlers
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Return a module-specific logger.
    Works seamlessly with root logger config.
    """
    return logging.getLogger(name)