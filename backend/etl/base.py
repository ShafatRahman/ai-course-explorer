"""
Abstract base classes for ETL components.

This module defines the interfaces that all scrapers and data processors
must implement, enabling:
- Consistent API across different data sources
- Easy addition of new data sources
- Testability through dependency injection
- Plugin architecture for scrapers
"""

from abc import ABC, abstractmethod
from typing import Optional

from ..models import Course, DataSource


class BaseScraper(ABC):
    """
    Abstract base class for all course scrapers.
    
    To add a new data source:
    1. Create a new class inheriting from BaseScraper
    2. Implement the `scrape()` method
    3. Implement the `get_source()` method
    4. Register in the ETL pipeline
    
    Example:
        class MyNewScraper(BaseScraper):
            def get_source(self) -> DataSource:
                return DataSource.MY_SOURCE  # Add to DataSource enum first
            
            async def scrape(self, limit=None) -> list[Course]:
                # Your scraping logic here
                return courses
    """
    
    @abstractmethod
    def get_source(self) -> DataSource:
        """
        Return the data source identifier for this scraper.
        
        Returns:
            DataSource enum value
        """
        pass
    
    @abstractmethod
    async def scrape(self, limit: Optional[int] = None) -> list[Course]:
        """
        Scrape courses from the data source.
        
        Args:
            limit: Optional limit on number of items to scrape (for testing)
        
        Returns:
            List of Course objects
        """
        pass
    
    def validate_course(self, course: Course) -> bool:
        """
        Validate that a course has required fields.
        
        Override this method to add source-specific validation.
        
        Args:
            course: Course to validate
        
        Returns:
            True if valid, False otherwise
        """
        return bool(course.course_code and course.title)


class BaseStorage(ABC):
    """
    Abstract base class for data storage backends.
    
    This allows swapping storage implementations:
    - File-based (JSON) for development
    - Database for production
    - Cloud storage for scalability
    
    Example:
        class PostgresStorage(BaseStorage):
            async def save_courses(self, courses):
                # Save to PostgreSQL
                pass
            
            async def load_courses(self):
                # Load from PostgreSQL
                pass
    """
    
    @abstractmethod
    async def save_courses(self, courses: list[Course]) -> bool:
        """
        Save courses to storage.
        
        Args:
            courses: List of courses to save
        
        Returns:
            True if successful
        """
        pass
    
    @abstractmethod
    async def load_courses(self) -> list[Course]:
        """
        Load courses from storage.
        
        Returns:
            List of courses
        """
        pass
    
    @abstractmethod
    async def clear(self) -> bool:
        """
        Clear all stored data.
        
        Returns:
            True if successful
        """
        pass


class BaseEmbedder(ABC):
    """
    Abstract base class for embedding models.
    
    Allows swapping embedding implementations:
    - SentenceTransformers (default, local)
    - OpenAI embeddings (API-based)
    - Custom models
    """
    
    @property
    @abstractmethod
    def dimension(self) -> int:
        """Return the embedding dimension."""
        pass
    
    @abstractmethod
    def embed_text(self, text: str) -> list[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
        
        Returns:
            Embedding vector as list of floats
        """
        pass
    
    @abstractmethod
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
        
        Returns:
            List of embedding vectors
        """
        pass


class BaseVectorStore(ABC):
    """
    Abstract base class for vector storage backends.
    
    Allows swapping vector store implementations:
    - FAISS (default, local)
    - Pinecone, Weaviate, Milvus (cloud/managed)
    - Chroma (local alternative)
    """
    
    @abstractmethod
    def add(self, embeddings: list[list[float]], metadata: list[dict]) -> bool:
        """
        Add embeddings with metadata to the store.
        
        Args:
            embeddings: List of embedding vectors
            metadata: List of metadata dicts (one per embedding)
        
        Returns:
            True if successful
        """
        pass
    
    @abstractmethod
    def search(
        self, 
        query_embedding: list[float], 
        top_k: int = 5,
        filters: Optional[dict] = None
    ) -> list[tuple[dict, float]]:
        """
        Search for similar vectors.
        
        Args:
            query_embedding: Query vector
            top_k: Number of results
            filters: Optional metadata filters
        
        Returns:
            List of (metadata, score) tuples
        """
        pass
    
    @abstractmethod
    def save(self, path: str) -> bool:
        """Save index to disk."""
        pass
    
    @abstractmethod
    def load(self, path: str) -> bool:
        """Load index from disk."""
        pass


class BaseLLM(ABC):
    """
    Abstract base class for LLM backends.
    
    Allows swapping LLM implementations:
    - Ollama (default, local)
    - OpenAI API
    - HuggingFace
    - Anthropic
    """
    
    @abstractmethod
    def generate(self, prompt: str, max_tokens: int = 500) -> str:
        """
        Generate text from prompt.
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
        
        Returns:
            Generated text
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the LLM backend is available."""
        pass
