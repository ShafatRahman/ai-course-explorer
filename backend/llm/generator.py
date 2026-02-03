"""
LangChain-based LLM Generator for RAG answer generation.

This module uses LangChain to provide:
- Unified interface across multiple LLM providers
- Built-in prompt templates and output parsing
- Streaming support
- Retry logic and error handling
- Memory and conversation history (optional)
- Caching for repeated queries

Supports:
- OpenRouter (Cerebras, Llama, Mistral - fast and cheap)
- Ollama (local, free)
- OpenAI
- HuggingFace
"""

import logging
from typing import Optional, AsyncIterator

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from langchain_core.callbacks import CallbackManager

from ..config import (
    OLLAMA_MODEL, OLLAMA_BASE_URL,
    OPENAI_API_KEY, OPENAI_MODEL,
    HUGGINGFACE_API_TOKEN,
    OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL
)

logger = logging.getLogger(__name__)


# System prompt for the academic advisor
SYSTEM_PROMPT = """You are a helpful academic advisor for Brown University students.
Your role is to help students find courses and answer questions about course offerings.
Based on the course information provided, give clear, helpful, and accurate answers.
If the information doesn't fully answer the question, acknowledge what's known and what's not.
Be concise but thorough. Do not make up information that isn't in the provided course data."""

# Prompt template for course queries
COURSE_QUERY_TEMPLATE = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", """Based on the following course information, please answer the student's question.

COURSE INFORMATION:
{context}

STUDENT QUESTION: {query}

Please provide a helpful, accurate answer based on the course information above.""")
])


class LangChainGenerator:
    """
    LangChain-based LLM generator with multiple backend support.
    
    Features:
    - Automatic backend detection and fallback
    - Streaming support
    - Configurable prompts
    - Output parsing
    - Retry logic
    - Built-in observability (local logging + optional LangSmith)
    """
    
    def __init__(
        self,
        preferred_backend: str = "auto",
        temperature: float = 0.7,
        max_tokens: int = 500,
        streaming: bool = False,
        enable_observability: bool = True
    ):
        """
        Initialize the LangChain generator.
        
        Args:
            preferred_backend: "ollama", "openai", "huggingface", or "auto"
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate
            streaming: Whether to enable streaming responses
            enable_observability: Whether to enable LLM call logging
        """
        self.preferred_backend = preferred_backend
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.streaming = streaming
        self.enable_observability = enable_observability
        
        self._llm = None
        self._chain = None
        self._backend_name: Optional[str] = None
        self._callbacks = []
        
        # Setup observability callbacks
        if enable_observability:
            try:
                from ..utils.observability import get_observability_callbacks, setup_langsmith
                setup_langsmith()  # Enable LangSmith if API key is set
                self._callbacks = get_observability_callbacks()
                logger.info("LLM observability enabled")
            except ImportError:
                logger.debug("Observability module not available")
    
    def _init_ollama(self):
        """Initialize Ollama LLM."""
        try:
            from langchain_ollama import ChatOllama
            
            llm = ChatOllama(
                model=OLLAMA_MODEL,
                base_url=OLLAMA_BASE_URL,
                temperature=self.temperature,
                num_predict=self.max_tokens,
            )
            # Test connection
            llm.invoke("test")
            logger.info(f"Initialized Ollama with model: {OLLAMA_MODEL}")
            return llm
        except Exception as e:
            logger.warning(f"Failed to initialize Ollama: {e}")
            return None
    
    def _init_openai(self):
        """Initialize OpenAI LLM."""
        if not OPENAI_API_KEY:
            return None
        
        try:
            from langchain_openai import ChatOpenAI
            
            llm = ChatOpenAI(
                model=OPENAI_MODEL,
                api_key=OPENAI_API_KEY,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            logger.info(f"Initialized OpenAI with model: {OPENAI_MODEL}")
            return llm
        except Exception as e:
            logger.warning(f"Failed to initialize OpenAI: {e}")
            return None
    
    def _init_huggingface(self):
        """Initialize HuggingFace LLM."""
        if not HUGGINGFACE_API_TOKEN:
            return None
        
        try:
            from langchain_huggingface import HuggingFaceEndpoint
            
            llm = HuggingFaceEndpoint(
                repo_id="mistralai/Mistral-7B-Instruct-v0.1",
                huggingfacehub_api_token=HUGGINGFACE_API_TOKEN,
                temperature=self.temperature,
                max_new_tokens=self.max_tokens,
            )
            logger.info("Initialized HuggingFace endpoint")
            return llm
        except Exception as e:
            logger.warning(f"Failed to initialize HuggingFace: {e}")
            return None
    
    def _init_openrouter(self):
        """
        Initialize OpenRouter LLM.
        
        OpenRouter provides access to many LLM providers including:
        - Cerebras (extremely fast inference)
        - Meta Llama models
        - Mistral models
        - And many more
        
        Get your API key at: https://openrouter.ai/
        """
        if not OPENROUTER_API_KEY:
            return None
        
        try:
            from langchain_openai import ChatOpenAI
            
            llm = ChatOpenAI(
                model=OPENROUTER_MODEL,
                api_key=OPENROUTER_API_KEY,
                base_url=OPENROUTER_BASE_URL,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                default_headers={
                    "HTTP-Referer": "https://ai-course-explorer.fly.dev",
                    "X-Title": "AI Course Explorer"
                }
            )
            logger.info(f"Initialized OpenRouter with model: {OPENROUTER_MODEL}")
            return llm
        except Exception as e:
            logger.warning(f"Failed to initialize OpenRouter: {e}")
            return None
    
    def _get_llm(self):
        """Get or initialize the LLM based on preference and availability."""
        if self._llm is not None:
            return self._llm
        
        # Order matters for auto-detection:
        # 1. OpenRouter (fast, cheap, many models including Cerebras)
        # 2. Ollama (local, free)
        # 3. OpenAI (reliable, paid)
        # 4. HuggingFace (free tier available)
        backends = {
            "openrouter": self._init_openrouter,
            "ollama": self._init_ollama,
            "openai": self._init_openai,
            "huggingface": self._init_huggingface,
        }
        
        if self.preferred_backend != "auto" and self.preferred_backend in backends:
            self._llm = backends[self.preferred_backend]()
            if self._llm:
                self._backend_name = self.preferred_backend
                return self._llm
        
        # Auto-detect: try each backend in order
        for name, init_fn in backends.items():
            self._llm = init_fn()
            if self._llm:
                self._backend_name = name
                return self._llm
        
        logger.warning("No LLM backend available")
        self._backend_name = "none"
        return None
    
    def _get_chain(self):
        """Get or create the LangChain chain."""
        if self._chain is not None:
            return self._chain
        
        llm = self._get_llm()
        if llm is None:
            return None
        
        # Create the chain: prompt -> llm -> output parser
        self._chain = COURSE_QUERY_TEMPLATE | llm | StrOutputParser()
        return self._chain
    
    def generate(self, query: str, context: str) -> str:
        """
        Generate an answer using LangChain.
        
        Args:
            query: User's question
            context: Retrieved course information
        
        Returns:
            Generated answer string
        """
        chain = self._get_chain()
        
        if chain is None:
            return self._generate_fallback(query, context)
        
        try:
            # Pass callbacks for observability
            config = {"callbacks": self._callbacks} if self._callbacks else {}
            response = chain.invoke(
                {"query": query, "context": context},
                config=config
            )
            return response.strip()
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return self._generate_fallback(query, context)
    
    async def agenerate(self, query: str, context: str) -> str:
        """
        Async version of generate.
        
        Args:
            query: User's question
            context: Retrieved course information
        
        Returns:
            Generated answer string
        """
        chain = self._get_chain()
        
        if chain is None:
            return self._generate_fallback(query, context)
        
        try:
            config = {"callbacks": self._callbacks} if self._callbacks else {}
            response = await chain.ainvoke(
                {"query": query, "context": context},
                config=config
            )
            return response.strip()
        except Exception as e:
            logger.error(f"Error in async generation: {e}")
            return self._generate_fallback(query, context)
    
    async def astream(self, query: str, context: str) -> AsyncIterator[str]:
        """
        Stream the response token by token.
        
        Args:
            query: User's question
            context: Retrieved course information
        
        Yields:
            Response tokens as they're generated
        """
        chain = self._get_chain()
        
        if chain is None:
            yield self._generate_fallback(query, context)
            return
        
        try:
            config = {"callbacks": self._callbacks} if self._callbacks else {}
            async for chunk in chain.astream(
                {"query": query, "context": context},
                config=config
            ):
                yield chunk
        except Exception as e:
            logger.error(f"Error in streaming: {e}")
            yield self._generate_fallback(query, context)
    
    def _generate_fallback(self, query: str, context: str) -> str:
        """Generate fallback response when no LLM is available."""
        return f"""Based on the course information I found, here's what I can tell you:

{context}

Note: For a more detailed, conversational answer, please configure an LLM backend.
See the README for setup instructions (Ollama, OpenAI, or HuggingFace)."""
    
    def get_backend_status(self) -> dict:
        """Get status of the LLM backend."""
        # Trigger initialization if not done
        self._get_llm()
        
        return {
            "active_backend": self._backend_name,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "streaming_enabled": self.streaming
        }


# Singleton instance
_langchain_generator: LangChainGenerator | None = None


def get_langchain_generator() -> LangChainGenerator:
    """Get or create the singleton LangChain generator."""
    global _langchain_generator
    if _langchain_generator is None:
        _langchain_generator = LangChainGenerator()
    return _langchain_generator
