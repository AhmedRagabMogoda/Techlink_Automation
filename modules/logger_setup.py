"""
=============================================================================
TechLink Solutions – Logging Configuration Module
=============================================================================
Configures both console (coloured) and file handlers for the automation
system. All modules import the same logger by name: 'techlink'.
=============================================================================
"""

import logging
import os
from datetime import datetime

# ANSI colour codes for console output
_COLOURS = {
    "DEBUG":    "\033[36m",   # Cyan
    "INFO":     "\033[32m",   # Green
    "WARNING":  "\033[33m",   # Yellow
    "ERROR":    "\033[31m",   # Red
    "CRITICAL": "\033[35m",   # Magenta
    "RESET":    "\033[0m",
}

LOG_DIR  = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
LOG_NAME = "techlink"


class _ColouredFormatter(logging.Formatter):
    """Console formatter with ANSI colour per log level."""

    FMT = "%(asctime)s  %(levelname)-9s  %(message)s"
    DATEFMT = "%Y-%m-%d %H:%M:%S"

    def format(self, record: logging.LogRecord) -> str:
        colour = _COLOURS.get(record.levelname, _COLOURS["RESET"])
        reset  = _COLOURS["RESET"]
        formatter = logging.Formatter(
            f"{colour}{self.FMT}{reset}", datefmt=self.DATEFMT
        )
        return formatter.format(record)


class _PlainFormatter(logging.Formatter):
    """Plain formatter for log files (no ANSI escapes)."""

    FMT    = "%(asctime)s  %(levelname)-9s  %(message)s"
    DATEFMT = "%Y-%m-%d %H:%M:%S"

    def __init__(self):
        super().__init__(fmt=self.FMT, datefmt=self.DATEFMT)


def setup_logger(level: int = logging.DEBUG) -> logging.Logger:
    """
    Create and return the 'techlink' logger with:
      • StreamHandler  – coloured output to stdout
      • FileHandler    – plain text written to logs/network_YYYYMMDD_HHMMSS.log

    Safe to call multiple times; returns the same logger instance.
    """
    logger = logging.getLogger(LOG_NAME)

    if logger.handlers:
        return logger  # Already configured

    logger.setLevel(level)
    os.makedirs(LOG_DIR, exist_ok=True)

    # -- Console handler
    ch = logging.StreamHandler()
    ch.setLevel(level)
    ch.setFormatter(_ColouredFormatter())
    logger.addHandler(ch)

    # -- File handler (timestamped)
    timestamp   = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file    = os.path.join(LOG_DIR, f"network_{timestamp}.log")
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(_PlainFormatter())
    logger.addHandler(fh)

    logger.info("Logger initialised  →  %s", log_file)
    return logger
