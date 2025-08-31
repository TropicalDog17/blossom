"""Logging configuration and utilities."""
import logging
import sys
from pathlib import Path
from typing import Optional
from rich.logging import RichHandler

def setup_logging(
    log_file: Optional[str] = None,
    log_level: str = "INFO",
    log_format: Optional[str] = None
) -> logging.Logger:
    """Set up logging configuration.
    
    Args:
        log_file: Path to log file
        log_level: Logging level
        log_format: Log format string
        
    Returns:
        Configured logger instance
    """
    # Create logger
    logger = logging.getLogger("blossom")
    logger.setLevel(log_level.upper())

    # Default format if none provided
    if log_format is None:
        log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # Create formatters
    file_formatter = logging.Formatter(log_format)
    console_formatter = logging.Formatter("%(message)s")

    # Console handler with Rich
    console_handler = RichHandler(
        rich_tracebacks=True,
        markup=True,
        show_time=False,
        show_path=False
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # File handler if log file specified
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    return logger

class LoggerMixin:
    """Mixin to add logging capabilities to a class."""

    def __init__(self, *args, **kwargs):
        """Initialize logger for the class."""
        super().__init__(*args, **kwargs)
        self.logger = logging.getLogger(f"blossom.{self.__class__.__name__}")

def log_exception(
    logger: logging.Logger,
    exc: Exception,
    message: str = "An error occurred"
) -> None:
    """Log an exception with traceback.
    
    Args:
        logger: Logger instance
        exc: Exception to log
        message: Optional message to prepend
    """
    logger.error(
        f"{message}: {str(exc)}",
        exc_info=True,
        stack_info=True
    )
