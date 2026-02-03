"""
Guardrails module for query validation and output sanitization.

This module provides:
- Query classification to detect off-topic requests
- Input validation and sanitization
- LLM output validation with Pydantic models
- Safety checks for generated content
"""

from .query_guard import (
    QueryGuard,
    QueryClassification,
    QueryCategory,
    get_query_guard,
)
from .output_validator import (
    OutputValidator,
    ValidatedResponse,
    CourseRecommendation,
    get_output_validator,
)

__all__ = [
    # Query guard
    "QueryGuard",
    "QueryClassification",
    "QueryCategory",
    "get_query_guard",
    # Output validator
    "OutputValidator",
    "ValidatedResponse",
    "CourseRecommendation",
    "get_output_validator",
]
