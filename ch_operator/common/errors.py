"""Error handling framework with custom exceptions and exit codes."""

import sys
from typing import Optional


class ClickHouseOperatorError(Exception):
    """Base exception for all ClickHouse Operator errors."""
    
    def __init__(self, message: str, exit_code: int = 1):
        self.message = message
        self.exit_code = exit_code
        super().__init__(self.message)


class ConfigurationError(ClickHouseOperatorError):
    """Raised when configuration is invalid."""
    
    def __init__(self, message: str):
        super().__init__(message, exit_code=2)


class SetupNotFoundError(ClickHouseOperatorError):
    """Raised when setup is not found."""
    
    def __init__(self, setup_name: str):
        super().__init__(f"Setup '{setup_name}' not found", exit_code=3)


class ConnectionError(ClickHouseOperatorError):
    """Raised when connection to ClickHouse fails."""
    
    def __init__(self, message: str):
        super().__init__(f"Connection error: {message}", exit_code=4)


class SchemaParseError(ClickHouseOperatorError):
    """Raised when DDL parsing fails."""
    
    def __init__(self, message: str, line: Optional[int] = None):
        if line:
            message = f"Parse error at line {line}: {message}"
        super().__init__(f"Schema parse error: {message}", exit_code=5)


class SchemaValidationError(ClickHouseOperatorError):
    """Raised when schema validation fails."""
    
    def __init__(self, message: str):
        super().__init__(f"Schema validation error: {message}", exit_code=6)


class MigrationError(ClickHouseOperatorError):
    """Raised when migration execution fails."""
    
    def __init__(self, message: str, step: Optional[int] = None):
        if step:
            message = f"Migration failed at step {step}: {message}"
        super().__init__(f"Migration error: {message}", exit_code=7)


class PlanValidationError(ClickHouseOperatorError):
    """Raised when plan validation fails."""
    
    def __init__(self, message: str, errors: Optional[list] = None):
        if errors:
            message = f"{message}\nErrors:\n" + "\n".join(f"  - {e}" for e in errors)
        super().__init__(f"Plan validation error: {message}", exit_code=8)


class KubernetesError(ClickHouseOperatorError):
    """Raised when Kubernetes operation fails."""
    
    def __init__(self, message: str):
        super().__init__(f"Kubernetes error: {message}", exit_code=9)


class AWSError(ClickHouseOperatorError):
    """Raised when AWS operation fails."""
    
    def __init__(self, message: str):
        super().__init__(f"AWS error: {message}", exit_code=10)


class OperationNotSupportedError(ClickHouseOperatorError):
    """Raised when operation is not supported for the setup."""
    
    def __init__(self, operation: str, reason: str):
        super().__init__(
            f"Operation '{operation}' not supported: {reason}",
            exit_code=11
        )


def handle_error(error: Exception) -> int:
    """Handle error and return appropriate exit code."""
    if isinstance(error, ClickHouseOperatorError):
        return error.exit_code
    return 1

