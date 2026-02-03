"""
Interfaces (Protocols) for the backend components.

Following Interface Segregation Principle (ISP) and Dependency Inversion Principle (DIP),
these protocols define the contracts that implementations must follow.

This allows:
- Easy swapping of implementations
- Better testability through mocking
- Clear separation of concerns
"""

from abc import abstractmethod
from typing import Protocol, Optional, runtime_checkable


@runtime_checkable
class Scraper(Protocol):
    """Protocol for course data scrapers (ISP: specific interface for scraping)."""
    
    @abstractmethod
    async def scrape(self, limit: Optional[int] = None) -> list[dict]:
        """Scrape courses from the data source."""
        ...
    
    @abstractmethod
    def get_source_name(self) -> str:
        """Return the name of the data source."""
        ...


@runtime_checkable
class Storage(Protocol):
    """Protocol for data storage (ISP: specific interface for storage)."""
    
    @abstractmethod
    async def save(self, data: list[dict]) -> bool:
        """Save data to storage."""
        ...
    
    @abstractmethod
    async def load(self) -> list[dict]:
        """Load data from storage."""
        ...
    
    @abstractmethod
    async def clear(self) -> bool:
        """Clear all stored data."""
        ...


@runtime_checkable
class Embedder(Protocol):
    """Protocol for text embedding models (ISP: specific interface for embedding)."""
    
    @property
    @abstractmethod
    def dimension(self) -> int:
        """Return the embedding dimension."""
        ...
    
    @abstractmethod
    def embed(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        ...
    
    @abstractmethod
    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        ...


@runtime_checkable
class VectorIndex(Protocol):
    """Protocol for vector similarity search (ISP: specific interface for search)."""
    
    @abstractmethod
    def add(self, embeddings: list[list[float]], ids: list[str]) -> None:
        """Add embeddings to the index."""
        ...
    
    @abstractmethod
    def search(self, query_embedding: list[float], top_k: int) -> list[tuple[str, float]]:
        """Search for similar vectors, returning (id, score) pairs."""
        ...
    
    @abstractmethod
    def save(self, path: str) -> None:
        """Save index to disk."""
        ...
    
    @abstractmethod
    def load(self, path: str) -> bool:
        """Load index from disk."""
        ...


@runtime_checkable
class TextGenerator(Protocol):
    """Protocol for text generation (ISP: specific interface for LLM)."""
    
    @abstractmethod
    def generate(self, prompt: str) -> str:
        """Generate text from a prompt."""
        ...
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the generator is available."""
        ...


@runtime_checkable
class Retriever(Protocol):
    """Protocol for document retrieval (ISP: specific interface for retrieval)."""
    
    @abstractmethod
    def retrieve(
        self,
        query: str,
        top_k: int,
        filters: Optional[dict] = None
    ) -> list[dict]:
        """Retrieve relevant documents for a query."""
        ...


@runtime_checkable
class AnswerGenerator(Protocol):
    """Protocol for RAG answer generation (ISP: combines retrieval + generation)."""
    
    @abstractmethod
    def answer(self, query: str, context: str) -> str:
        """Generate an answer given query and context."""
        ...
