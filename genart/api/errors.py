"""Structured error handling."""

from typing import Dict, Any, Optional
from enum import Enum


class ErrorCode(str, Enum):
    """API error codes."""
    INVALID_SKETCH = "INVALID_SKETCH"
    SCHEMA_VALIDATION_FAILED = "SCHEMA_VALIDATION_FAILED"
    META_RESOLUTION_CONFLICT = "META_RESOLUTION_CONFLICT"
    COMPATIBILITY_ERROR = "COMPATIBILITY_ERROR"
    RENDER_FAILED = "RENDER_FAILED"
    DB_ERROR = "DB_ERROR"
    INVALID_REQUEST = "INVALID_REQUEST"
    ARTIFACT_NOT_FOUND = "ARTIFACT_NOT_FOUND"
    JOB_NOT_FOUND = "JOB_NOT_FOUND"
    INVALID_SEED_POLICY = "INVALID_SEED_POLICY"
    STORAGE_LIMIT_EXCEEDED = "STORAGE_LIMIT_EXCEEDED"


class APIError(Exception):
    """Structured API error."""
    
    def __init__(
        self,
        error_code: ErrorCode,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        status_code: int = 400,
    ):
        """Initialize API error.
        
        Args:
            error_code: Error code
            message: Error message
            details: Additional error details
            status_code: HTTP status code
        """
        self.error_code = error_code
        self.message = message
        self.details = details or {}
        self.status_code = status_code
        super().__init__(message)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "error_code": self.error_code.value,
            "message": self.message,
            "details": self.details,
        }

