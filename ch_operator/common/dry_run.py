"""Simple dry-run wrapper utilities for logging operations without execution."""

import logging
from functools import wraps
from typing import Callable, TypeVar, Any, Optional

T = TypeVar('T')

logger = logging.getLogger(__name__)


def dry_run_wrapper(operation_name: str):
    """
    Decorator to wrap operations with dry-run support.
    
    Args:
        operation_name: Name of the operation for logging
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, dry_run: bool = False, **kwargs) -> Optional[T]:
            if dry_run:
                logger.info(f"[DRY-RUN] Would execute: {operation_name}")
                logger.info(f"[DRY-RUN] Parameters: {kwargs}")
                log_dry_run_operation(operation_name, args, kwargs)
                return None
            else:
                return func(*args, **kwargs)
        return wrapper
    return decorator


def log_dry_run_operation(operation: str, args: tuple, kwargs: dict) -> None:
    """Log detailed information about what would be executed."""
    logger.info(f"[DRY-RUN] Operation: {operation}")
    for key, value in kwargs.items():
        # Don't log sensitive values
        if 'password' in key.lower() or 'secret' in key.lower():
            logger.info(f"[DRY-RUN]   {key}: <hidden>")
        else:
            logger.info(f"[DRY-RUN]   {key}: {value}")


def create_mock_result(operation_name: str) -> dict:
    """Create a mock result for dry-run operations."""
    return {
        "dry_run": True,
        "operation": operation_name,
        "result": "not_executed"
    }


def check_dry_run(dry_run: bool, operation: str, **details) -> None:
    """
    Check if in dry-run mode and log operation details.
    
    Args:
        dry_run: Whether in dry-run mode
        operation: Operation name
        **details: Additional details to log
    """
    if dry_run:
        logger.info(f"[DRY-RUN] Would execute: {operation}")
        for key, value in details.items():
            if 'password' in key.lower() or 'secret' in key.lower():
                logger.info(f"[DRY-RUN]   {key}: <hidden>")
            else:
                logger.info(f"[DRY-RUN]   {key}: {value}")

