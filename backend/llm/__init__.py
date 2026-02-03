# LLM package
"""
LLM generators for RAG answer generation.

The generator is based on LangChain which provides:
- Unified interface across Ollama, OpenAI, HuggingFace
- Streaming support
- Async support
- Prompt templates
"""

from .generator import (
    LangChainGenerator,
    get_langchain_generator,
    SYSTEM_PROMPT,
    COURSE_QUERY_TEMPLATE,
)

# Default exports
LLMGenerator = LangChainGenerator
get_generator = get_langchain_generator

__all__ = [
    "LLMGenerator",
    "get_generator",
    "LangChainGenerator",
    "get_langchain_generator",
    "SYSTEM_PROMPT",
    "COURSE_QUERY_TEMPLATE",
]
