# Utils package
"""
Utility modules for the AI Course Explorer.

- time_parser: Structured time filtering for meeting times
- logging_config: Enhanced logging with file output
- observability: LLM call tracking and LangSmith integration
"""

from .time_parser import TimeFilter, parse_time_query, filter_by_time, parse_meeting_time
from .logging_config import setup_logging, get_log_dir, get_llm_logger, get_query_logger
from .observability import (
    ObservabilityCallbackHandler,
    setup_langsmith,
    get_observability_callbacks,
    get_observability_handler,
)

__all__ = [
    # Time parsing
    "TimeFilter",
    "parse_time_query", 
    "filter_by_time",
    "parse_meeting_time",
    # Logging
    "setup_logging",
    "get_log_dir",
    "get_llm_logger",
    "get_query_logger",
    # Observability
    "ObservabilityCallbackHandler",
    "setup_langsmith",
    "get_observability_callbacks",
    "get_observability_handler",
]
