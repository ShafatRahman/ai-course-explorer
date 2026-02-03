"""
LLM Observability for LangChain.

Provides:
1. LangSmith integration (cloud tracing)
2. Custom callback handler for local logging
3. Token usage tracking
4. Latency metrics

Setup LangSmith:
    1. Create account at https://smith.langchain.com/
    2. Create API key
    3. Set environment variables:
        LANGCHAIN_TRACING_V2=true
        LANGCHAIN_API_KEY=your_api_key
        LANGCHAIN_PROJECT=ai-course-explorer
"""

import logging
import os
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage
from langchain_core.outputs import LLMResult

from .logging_config import get_llm_logger

logger = logging.getLogger(__name__)


class ObservabilityCallbackHandler(BaseCallbackHandler):
    """
    Custom callback handler for LLM observability.
    
    Tracks:
    - LLM calls (start/end/error)
    - Latency
    - Token usage
    - Prompts and responses
    """
    
    def __init__(self, log_prompts: bool = True, log_responses: bool = True):
        """
        Initialize the callback handler.
        
        Args:
            log_prompts: Whether to log full prompts
            log_responses: Whether to log full responses
        """
        super().__init__()
        self.log_prompts = log_prompts
        self.log_responses = log_responses
        self.llm_logger = get_llm_logger()
        
        # Track in-flight calls
        self._call_starts: Dict[UUID, dict] = {}
    
    def on_llm_start(
        self,
        serialized: Dict[str, Any],
        prompts: List[str],
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> None:
        """Called when LLM starts processing."""
        self._call_starts[run_id] = {
            "start_time": time.time(),
            "prompts": prompts,
            "model": serialized.get("name", "unknown"),
            "metadata": metadata or {},
        }
        
        model_name = serialized.get("name", "unknown")
        logger.debug(f"LLM call started: {model_name} (run_id={run_id})")
    
    def on_chat_model_start(
        self,
        serialized: Dict[str, Any],
        messages: List[List[BaseMessage]],
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> None:
        """Called when chat model starts processing."""
        # Convert messages to string for logging
        prompts = []
        for msg_list in messages:
            prompt_parts = []
            for msg in msg_list:
                prompt_parts.append(f"{msg.type}: {msg.content}")
            prompts.append("\n".join(prompt_parts))
        
        self._call_starts[run_id] = {
            "start_time": time.time(),
            "prompts": prompts,
            "model": serialized.get("name", serialized.get("id", ["unknown"])[-1] if isinstance(serialized.get("id"), list) else "unknown"),
            "metadata": metadata or {},
        }
        
        logger.debug(f"Chat model call started (run_id={run_id})")
    
    def on_llm_end(
        self,
        response: LLMResult,
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> None:
        """Called when LLM finishes processing."""
        call_data = self._call_starts.pop(run_id, None)
        if not call_data:
            return
        
        latency_ms = (time.time() - call_data["start_time"]) * 1000
        
        # Extract response text
        response_text = ""
        if response.generations:
            for gen_list in response.generations:
                for gen in gen_list:
                    response_text += gen.text
        
        # Extract token usage if available
        tokens_in = None
        tokens_out = None
        if response.llm_output:
            token_usage = response.llm_output.get("token_usage", {})
            tokens_in = token_usage.get("prompt_tokens")
            tokens_out = token_usage.get("completion_tokens")
        
        # Log the call
        prompt = call_data["prompts"][0] if call_data["prompts"] else ""
        
        self.llm_logger.log_call(
            backend="langchain",
            model=call_data["model"],
            prompt=prompt if self.log_prompts else f"[{len(prompt)} chars]",
            response=response_text if self.log_responses else f"[{len(response_text)} chars]",
            latency_ms=latency_ms,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            metadata=call_data["metadata"]
        )
        
        logger.info(f"LLM call completed: {call_data['model']} - {latency_ms:.2f}ms")
    
    def on_llm_error(
        self,
        error: Union[Exception, KeyboardInterrupt],
        *,
        run_id: UUID,
        parent_run_id: Optional[UUID] = None,
        **kwargs: Any,
    ) -> None:
        """Called when LLM errors."""
        call_data = self._call_starts.pop(run_id, None)
        latency_ms = 0
        if call_data:
            latency_ms = (time.time() - call_data["start_time"]) * 1000
        
        prompt = ""
        if call_data and call_data.get("prompts"):
            prompt = call_data["prompts"][0]
        
        self.llm_logger.log_call(
            backend="langchain",
            model=call_data["model"] if call_data else "unknown",
            prompt=prompt if self.log_prompts else f"[{len(prompt)} chars]",
            response="",
            latency_ms=latency_ms,
            error=str(error),
            metadata=call_data.get("metadata", {}) if call_data else {}
        )
        
        logger.error(f"LLM call failed: {error}")


def setup_langsmith(
    project_name: str = "ai-course-explorer",
    enabled: bool = True
) -> bool:
    """
    Setup LangSmith tracing.
    
    Requires:
        - LANGCHAIN_API_KEY environment variable
    
    Args:
        project_name: Name for the LangSmith project
        enabled: Whether to enable tracing
    
    Returns:
        True if LangSmith is configured, False otherwise
    """
    api_key = os.getenv("LANGCHAIN_API_KEY")
    
    if not api_key:
        logger.info("LangSmith not configured (LANGCHAIN_API_KEY not set)")
        return False
    
    if enabled:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_PROJECT"] = project_name
        logger.info(f"LangSmith enabled for project: {project_name}")
        return True
    else:
        os.environ["LANGCHAIN_TRACING_V2"] = "false"
        return False


def get_observability_callbacks(
    log_prompts: bool = True,
    log_responses: bool = True
) -> List[BaseCallbackHandler]:
    """
    Get callback handlers for LLM observability.
    
    Returns list of callbacks to pass to LangChain LLMs.
    """
    callbacks = [
        ObservabilityCallbackHandler(
            log_prompts=log_prompts,
            log_responses=log_responses
        )
    ]
    
    return callbacks


# Singleton callback handler
_observability_handler: Optional[ObservabilityCallbackHandler] = None


def get_observability_handler() -> ObservabilityCallbackHandler:
    """Get the singleton observability handler."""
    global _observability_handler
    if _observability_handler is None:
        _observability_handler = ObservabilityCallbackHandler()
    return _observability_handler
