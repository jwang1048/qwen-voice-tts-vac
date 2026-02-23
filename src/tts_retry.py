#!/usr/bin/env python3
"""
tts_retry.py - Retry logic with exponential backoff

Provides retry_with_backoff function for handling transient failures
in TTS operations (network issues, API rate limits, etc.).
"""

import time
import logging
import dataclasses
from typing import Callable, TypeVar, Optional, Type
from functools import wraps

# Import TTS exceptions if available
try:
    from .tts_exceptions import TTSError, RetryExhaustedError
    TTS_EXCEPTIONS_AVAILABLE = True
except ImportError:
    TTS_EXCEPTIONS_AVAILABLE = False
    TTSError = Exception

# Type variable for return type
T = TypeVar('T')

# Configure logging
logger = logging.getLogger(__name__)


def retry_with_backoff(
    func: Callable[..., T],
    retry_config: 'RetryConfig',
    operation_name: str = "Operation",
    exceptions: tuple = None,
    on_retry: Optional[Callable[[int, Exception], None]] = None
) -> T:
    """
    Execute function with retry logic and exponential backoff.

    Args:
        func: Function to execute
        retry_config: RetryConfig instance with retry parameters
        operation_name: Name of operation for logging
        exceptions: Tuple of exception types to catch and retry (deprecated, use retry_config.retryable_exceptions)
        on_retry: Optional callback called on each retry (attempt, error)

    Returns:
        Return value of func if successful

    Raises:
        RetryExhaustedError: If all retry attempts are exhausted
        TimeoutError: If operation times out
        Exception: If an exception not in exceptions tuple is raised
    """
    # Use retryable_exceptions from config if provided
    if exceptions is None:
        exceptions = retry_config.retryable_exceptions

    last_exception = None

    for attempt in range(retry_config.max_attempts):
        try:
            # Attempt the operation
            start_time = time.time()

            if retry_config.timeout:
                # Run with timeout using signal (Unix only)
                try:
                    import signal

                    def timeout_handler(signum, frame):
                        raise TimeoutError(f"{operation_name} timed out after {retry_config.timeout} seconds")

                    old_handler = signal.signal(signal.SIGALRM, timeout_handler)
                    signal.alarm(int(retry_config.timeout))
                    try:
                        result = func()
                    finally:
                        signal.alarm(0)
                        signal.signal(signal.SIGALRM, old_handler)
                except (ImportError, ValueError, AttributeError):
                    # Signal not available (Windows or not in main thread), use time check
                    result = func()
                    elapsed = time.time() - start_time
                    if elapsed > retry_config.timeout:
                        raise TimeoutError(f"{operation_name} timed out after {retry_config.timeout} seconds")
            else:
                result = func()

            # If we get here, operation succeeded
            if attempt > 0:
                logger.info(f"{operation_name} succeeded after {attempt} retries")

            return result

        except exceptions as e:
            last_exception = e

            # If this was the last attempt, raise retry exhausted error
            if attempt >= retry_config.max_attempts - 1:
                logger.error(
                    f"{operation_name} failed after {retry_config.max_attempts} attempts. "
                    f"Final error: {e}"
                )

                if TTS_EXCEPTIONS_AVAILABLE:
                    raise RetryExhaustedError(
                        f"{operation_name} failed after {retry_config.max_attempts} attempts",
                        attempts=retry_config.max_attempts,
                        last_error=e
                    ) from e
                else:
                    raise Exception(
                        f"{operation_name} failed after {retry_config.max_attempts} attempts: {e}"
                    ) from e

            # Calculate delay for next retry
            delay = calculate_delay(attempt, retry_config)

            logger.warning(
                f"{operation_name} failed (attempt {attempt + 1}/{retry_config.max_attempts}): {e}. "
                f"Retrying in {delay:.2f}s..."
            )

            # Call on_retry callback if provided
            if on_retry:
                try:
                    on_retry(attempt + 1, e)
                except Exception as callback_error:
                    logger.warning(f"on_retry callback failed: {callback_error}")

            # Wait before next attempt
            time.sleep(delay)

    # This should never be reached, but just in case
    if TTS_EXCEPTIONS_AVAILABLE:
        raise RetryExhaustedError(
            f"{operation_name} failed",
            attempts=retry_config.max_attempts,
            last_error=last_exception
        )
    else:
        raise Exception(f"{operation_name} failed: {last_exception}") from last_exception


def retry_decorator(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    exponential_base: float = 2.0,
    operation_name: str = "Operation",
    exceptions: tuple = (Exception,)
):
    """
    Decorator for automatic retry with exponential backoff.

    Args:
        max_attempts: Maximum number of retry attempts
        base_delay: Initial delay between retries (seconds)
        max_delay: Maximum delay between retries (seconds)
        exponential_base: Base for exponential backoff
        operation_name: Name of operation for logging
        exceptions: Tuple of exception types to catch and retry

    Returns:
        Decorator function
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            # Import RetryConfig from config module
            from .tts_config import RetryConfig

            retry_config = RetryConfig(
                max_attempts=max_attempts,
                base_delay=base_delay,
                max_delay=max_delay,
                exponential_base=exponential_base,
                retryable_exceptions=exceptions
            )

            return retry_with_backoff(
                lambda: func(*args, **kwargs),
                retry_config,
                operation_name,
                exceptions
            )

        return wrapper
    return decorator


class RetryConfig:
    """
    Configuration for retry logic with exponential backoff.
    """

    def __init__(
        self,
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True,
        jitter_factor: float = 0.1,
        timeout: float = None,
        retryable_exceptions: tuple = (Exception,)
    ):
        """
        Initialize retry configuration.

        Args:
            max_attempts: Maximum number of retry attempts
            base_delay: Initial delay between retries (seconds)
            max_delay: Maximum delay between retries (seconds)
            exponential_base: Base for exponential backoff calculation
            jitter: Whether to add random jitter to delays
            jitter_factor: Maximum jitter as fraction of delay
            timeout: Timeout for each retry attempt (seconds)
            retryable_exceptions: Tuple of exception types to retry
        """
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.jitter_factor = jitter_factor
        self.timeout = timeout
        self.retryable_exceptions = retryable_exceptions

    def get_delay(self, attempt: int) -> float:
        """
        Calculate delay for given attempt number.

        Args:
            attempt: Attempt number (0-indexed)

        Returns:
            Delay in seconds
        """
        delay = self.base_delay * (self.exponential_base ** attempt)
        delay = min(delay, self.max_delay)

        # Add jitter if enabled
        if self.jitter:
            import random
            jitter_amount = delay * self.jitter_factor * (random.random() * 2 - 1)
            delay = max(0, delay + jitter_amount)

        return delay

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"RetryConfig(max_attempts={self.max_attempts}, "
            f"base_delay={self.base_delay}, max_delay={self.max_delay}, "
            f"jitter={self.jitter})"
        )


# Default retry configuration
DEFAULT_RETRY_CONFIG = RetryConfig(
    max_attempts=3,
    base_delay=1.0,
    max_delay=60.0,
    exponential_base=2.0
)

# Aggressive retry configuration (more attempts, shorter delays)
AGGRESSIVE_RETRY_CONFIG = RetryConfig(
    max_attempts=5,
    base_delay=0.5,
    max_delay=10.0,
    exponential_base=1.5
)

# Conservative retry configuration (fewer attempts, longer delays)
CONSERVATIVE_RETRY_CONFIG = RetryConfig(
    max_attempts=2,
    base_delay=2.0,
    max_delay=60.0,
    exponential_base=3.0
)


def calculate_delay(attempt: int, config: RetryConfig) -> float:
    """
    Calculate delay for a given retry attempt.

    Args:
        attempt: Attempt number (0-indexed)
        config: RetryConfig instance

    Returns:
        Delay in seconds
    """
    # First attempt has no delay
    if attempt == 0:
        return 0.0

    delay = config.base_delay * (config.exponential_base ** (attempt - 1))
    delay = min(delay, config.max_delay)

    # Add jitter if enabled
    if config.jitter:
        import random
        jitter_amount = delay * config.jitter_factor * (random.random() * 2 - 1)
        delay = max(0, delay + jitter_amount)

    return delay


@dataclasses.dataclass
class RetryStats:
    """Statistics for retry operations."""

    attempts: int = 0
    total_time: float = 0.0
    successful: bool = False
    last_error: Optional[Exception] = None
    delays: list = dataclasses.field(default_factory=list)

    def add_attempt(self, delay: float):
        """Add an attempt with delay time."""
        self.attempts += 1
        self.delays.append(delay)
        self.total_time += delay

    def set_success(self):
        """Mark the operation as successful."""
        self.successful = True

    def set_error(self, error: Exception):
        """Set the last error."""
        self.last_error = str(error)

    def __str__(self) -> str:
        """String representation."""
        status = "SUCCESS" if self.successful else "FAILED"
        return f"RetryStats(status={status}, attempts={self.attempts}, total_time={self.total_time:.2f}s)"
