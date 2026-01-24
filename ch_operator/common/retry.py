"""Retry logic with exponential backoff for transient failures."""

import random
import time
from functools import wraps
from typing import Callable, TypeVar, Optional, List, Type

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    Retrying,
    RetryError,
)

from ch_operator.common.errors import ClickHouseOperatorError

T = TypeVar('T')


def retry_with_backoff(
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_base: float = 2.0,
    jitter: bool = True,
    retryable_exceptions: Optional[List[Type[Exception]]] = None
):
    """
    Decorator for retrying functions with exponential backoff.
    
    Args:
        max_attempts: Maximum number of retry attempts
        initial_delay: Initial delay in seconds
        max_delay: Maximum delay in seconds
        exponential_base: Base for exponential backoff
        jitter: Whether to add random jitter to delays
        retryable_exceptions: List of exception types to retry on
    """
    if retryable_exceptions is None:
        retryable_exceptions = [Exception]
    
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            attempt = 0
            last_exception = None
            
            while attempt < max_attempts:
                try:
                    return func(*args, **kwargs)
                except tuple(retryable_exceptions) as e:
                    attempt += 1
                    last_exception = e
                    
                    if attempt >= max_attempts:
                        break
                    
                    # Calculate delay with exponential backoff
                    delay = min(
                        initial_delay * (exponential_base ** (attempt - 1)),
                        max_delay
                    )
                    
                    # Add jitter if enabled
                    if jitter:
                        jitter_amount = delay * 0.1 * random.random()
                        delay = delay + jitter_amount
                    
                    time.sleep(delay)
            
            # Re-raise last exception
            raise last_exception
        
        return wrapper
    return decorator


def retry_clickhouse_operation(
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 30.0
):
    """Retry decorator specifically for ClickHouse operations."""
    return retry_with_backoff(
        max_attempts=max_attempts,
        initial_delay=initial_delay,
        max_delay=max_delay,
        retryable_exceptions=[
            ConnectionError,
            TimeoutError,
            # Add ClickHouse-specific exceptions as needed
        ]
    )


def retry_kubernetes_operation(
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 30.0
):
    """Retry decorator specifically for Kubernetes operations."""
    return retry_with_backoff(
        max_attempts=max_attempts,
        initial_delay=initial_delay,
        max_delay=max_delay,
        retryable_exceptions=[
            ConnectionError,
            TimeoutError,
            # Add Kubernetes-specific exceptions as needed
        ]
    )


def retry_aws_operation(
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 30.0
):
    """Retry decorator specifically for AWS operations."""
    return retry_with_backoff(
        max_attempts=max_attempts,
        initial_delay=initial_delay,
        max_delay=max_delay,
        retryable_exceptions=[
            ConnectionError,
            TimeoutError,
            # Add AWS-specific exceptions as needed
        ]
    )

