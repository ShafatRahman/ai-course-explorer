"""
Enhanced logging configuration with file output and LLM observability.

Features:
- Console + file logging
- Rotating log files
- Structured JSON logging option
- LLM call logging for observability
"""

import json
import logging
import os
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

# Default log directory
DEFAULT_LOG_DIR = Path(__file__).parent.parent.parent / "logs"


def get_log_dir() -> Path:
    """Get the log directory path."""
    log_dir = Path(os.getenv("LOG_DIR", str(DEFAULT_LOG_DIR)))
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields
        if hasattr(record, "extra_data"):
            log_data["extra"] = record.extra_data
        
        return json.dumps(log_data)


class LLMCallLogger:
    """
    Logger for LLM calls to track:
    - Prompts sent
    - Responses received
    - Latency
    - Token usage (if available)
    - Errors
    """
    
    def __init__(self, log_dir: Optional[Path] = None):
        self.log_dir = log_dir or get_log_dir()
        self.logger = logging.getLogger("llm_calls")
        
        # Create dedicated file handler for LLM calls
        llm_log_path = self.log_dir / "llm_calls.jsonl"
        handler = RotatingFileHandler(
            llm_log_path,
            maxBytes=50 * 1024 * 1024,  # 50MB
            backupCount=5
        )
        handler.setFormatter(JSONFormatter())
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)
    
    def log_call(
        self,
        backend: str,
        model: str,
        prompt: str,
        response: str,
        latency_ms: float,
        tokens_in: Optional[int] = None,
        tokens_out: Optional[int] = None,
        error: Optional[str] = None,
        metadata: Optional[dict] = None
    ):
        """Log an LLM call."""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "backend": backend,
            "model": model,
            "prompt_length": len(prompt),
            "prompt_preview": prompt[:500] + "..." if len(prompt) > 500 else prompt,
            "response_length": len(response) if response else 0,
            "response_preview": (response[:500] + "...") if response and len(response) > 500 else response,
            "latency_ms": round(latency_ms, 2),
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "error": error,
            "metadata": metadata or {}
        }
        
        # Log as JSON line
        self.logger.info(json.dumps(log_entry))


class QueryLogger:
    """
    Logger for search queries to track:
    - Query text
    - Filters applied
    - Results count
    - Latency
    """
    
    def __init__(self, log_dir: Optional[Path] = None):
        self.log_dir = log_dir or get_log_dir()
        self.logger = logging.getLogger("queries")
        
        # Create dedicated file handler for queries
        query_log_path = self.log_dir / "queries.jsonl"
        handler = RotatingFileHandler(
            query_log_path,
            maxBytes=50 * 1024 * 1024,  # 50MB
            backupCount=5
        )
        handler.setFormatter(JSONFormatter())
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)
    
    def log_query(
        self,
        query: str,
        department: Optional[str],
        source: Optional[str],
        top_k: int,
        num_results: int,
        latency_ms: float,
        time_filter: Optional[dict] = None,
        metadata: Optional[dict] = None
    ):
        """Log a search query."""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "query": query,
            "filters": {
                "department": department,
                "source": source,
                "top_k": top_k,
                "time_filter": time_filter
            },
            "num_results": num_results,
            "latency_ms": round(latency_ms, 2),
            "metadata": metadata or {}
        }
        
        self.logger.info(json.dumps(log_entry))


def setup_logging(
    level: str = "INFO",
    log_to_file: bool = True,
    json_format: bool = False,
    log_dir: Optional[Path] = None
) -> dict:
    """
    Set up enhanced logging for the application.
    
    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR)
        log_to_file: Whether to log to files
        json_format: Use JSON format for console output
        log_dir: Custom log directory
    
    Returns:
        Dict with logger info (log_dir, handlers, etc.)
    """
    log_dir = log_dir or get_log_dir()
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Remove existing handlers
    root_logger.handlers = []
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    
    if json_format:
        console_handler.setFormatter(JSONFormatter())
    else:
        console_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
    
    root_logger.addHandler(console_handler)
    
    handlers_info = {"console": True}
    
    # File handlers
    if log_to_file:
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Main application log
        app_log_path = log_dir / "app.log"
        file_handler = RotatingFileHandler(
            app_log_path,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        root_logger.addHandler(file_handler)
        
        # Error log (errors only)
        error_log_path = log_dir / "error.log"
        error_handler = RotatingFileHandler(
            error_log_path,
            maxBytes=10 * 1024 * 1024,
            backupCount=5
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s\n%(pathname)s:%(lineno)d'
        ))
        root_logger.addHandler(error_handler)
        
        handlers_info.update({
            "app_log": str(app_log_path),
            "error_log": str(error_log_path),
            "log_dir": str(log_dir)
        })
    
    logging.info(f"Logging configured: level={level}, log_dir={log_dir}")
    
    return handlers_info


# Singleton instances
_llm_logger: Optional[LLMCallLogger] = None
_query_logger: Optional[QueryLogger] = None


def get_llm_logger() -> LLMCallLogger:
    """Get the singleton LLM call logger."""
    global _llm_logger
    if _llm_logger is None:
        _llm_logger = LLMCallLogger()
    return _llm_logger


def get_query_logger() -> QueryLogger:
    """Get the singleton query logger."""
    global _query_logger
    if _query_logger is None:
        _query_logger = QueryLogger()
    return _query_logger
