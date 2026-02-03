"""
Service Container - Dependency Injection container.

Following the Dependency Inversion Principle (DIP), this container
manages the creation and wiring of all service dependencies.

Benefits:
- Centralized dependency management
- Easy to swap implementations
- Testable through mock injection
"""

import json
import logging
from pathlib import Path
from typing import Optional

from ..config import COURSES_FILE, FAISS_INDEX_FILE, METADATA_FILE
from .course_service import CourseService
from .search_service import SearchService

logger = logging.getLogger(__name__)


class ServiceContainer:
    """
    Dependency injection container for application services.
    
    Manages the lifecycle and wiring of:
    - CourseService
    - SearchService
    - Embedder
    - VectorIndex
    - Generator
    
    Usage:
        container = ServiceContainer()
        container.initialize()
        
        course_service = container.course_service
        search_service = container.search_service
    """
    
    def __init__(self):
        """Initialize the container with no services."""
        self._course_service: Optional[CourseService] = None
        self._search_service: Optional[SearchService] = None
        self._embedder = None
        self._vector_store = None
        self._generator = None
        self._initialized = False
    
    def initialize(self, load_data: bool = True) -> None:
        """
        Initialize all services.
        
        Args:
            load_data: Whether to load course data from disk
        """
        if self._initialized:
            return
        
        logger.info("Initializing service container...")
        
        # Initialize embedder
        self._init_embedder()
        
        # Initialize vector store
        self._init_vector_store()
        
        # Initialize generator
        self._init_generator()
        
        # Initialize course service
        self._course_service = CourseService()
        
        # Initialize search service with dependencies
        self._search_service = SearchService(
            embedder=self._embedder,
            vector_index=self._vector_store,
            generator=self._generator
        )
        
        # Load data if requested
        if load_data:
            self._load_data()
        
        self._initialized = True
        logger.info("Service container initialized")
    
    def _init_embedder(self) -> None:
        """Initialize the embedding model."""
        try:
            from ..rag.embeddings import EmbeddingModel
            self._embedder = EmbeddingModelAdapter(EmbeddingModel())
        except Exception as e:
            logger.warning(f"Failed to initialize embedder: {e}")
    
    def _init_vector_store(self) -> None:
        """Initialize the vector store."""
        try:
            from ..rag.vector_store import VectorStore
            store = VectorStore()
            self._vector_store = VectorStoreAdapter(store)
        except Exception as e:
            logger.warning(f"Failed to initialize vector store: {e}")
    
    def _init_generator(self) -> None:
        """Initialize the LLM generator."""
        try:
            from ..llm import get_generator
            gen = get_generator()
            self._generator = GeneratorAdapter(gen)
        except Exception as e:
            logger.warning(f"Failed to initialize generator: {e}")
    
    def _load_data(self) -> None:
        """Load course data from disk."""
        if not COURSES_FILE.exists():
            logger.warning(f"Course file not found: {COURSES_FILE}")
            return
        
        try:
            with open(COURSES_FILE, 'r') as f:
                courses = json.load(f)
            
            self._course_service.load_courses(courses)
            self._search_service.index_courses(courses)
            
            logger.info(f"Loaded {len(courses)} courses")
        except Exception as e:
            logger.error(f"Failed to load course data: {e}")
    
    @property
    def course_service(self) -> CourseService:
        """Get the course service."""
        if not self._initialized:
            self.initialize()
        return self._course_service
    
    @property
    def search_service(self) -> SearchService:
        """Get the search service."""
        if not self._initialized:
            self.initialize()
        return self._search_service
    
    @property
    def is_initialized(self) -> bool:
        """Check if container is initialized."""
        return self._initialized


# Adapter classes to conform existing implementations to interfaces

class EmbeddingModelAdapter:
    """Adapter for EmbeddingModel to conform to Embedder interface."""
    
    def __init__(self, model):
        self._model = model
    
    @property
    def dimension(self) -> int:
        return self._model.dimension
    
    def embed(self, text: str) -> list[float]:
        return self._model.embed_text(text).tolist()
    
    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return self._model.embed_texts(texts).tolist()


class VectorStoreAdapter:
    """Adapter for VectorStore to conform to VectorIndex interface."""
    
    def __init__(self, store):
        self._store = store
        self._id_to_idx: dict[str, int] = {}
        self._idx_to_id: dict[int, str] = {}
    
    def add(self, embeddings: list[list[float]], ids: list[str]) -> None:
        import numpy as np
        import faiss
        
        # Store ID mapping
        for i, id_ in enumerate(ids):
            self._id_to_idx[id_] = i
            self._idx_to_id[i] = id_
        
        # Build index
        arr = np.array(embeddings, dtype=np.float32)
        faiss.normalize_L2(arr)
        
        self._store.index = faiss.IndexFlatIP(arr.shape[1])
        self._store.index.add(arr)
    
    def search(self, query_embedding: list[float], top_k: int) -> list[tuple[str, float]]:
        import numpy as np
        import faiss
        
        if self._store.index is None:
            return []
        
        arr = np.array([query_embedding], dtype=np.float32)
        faiss.normalize_L2(arr)
        
        scores, indices = self._store.index.search(arr, top_k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0 and idx in self._idx_to_id:
                results.append((self._idx_to_id[idx], float(score)))
        
        return results
    
    def save(self, path: str) -> None:
        self._store.save()
    
    def load(self, path: str) -> bool:
        return self._store.load()


class GeneratorAdapter:
    """Adapter for LangChainGenerator to conform to TextGenerator interface."""
    
    def __init__(self, generator):
        self._generator = generator
    
    def generate(self, prompt: str) -> str:
        # Extract query and context from prompt
        return self._generator.generate(prompt, "")
    
    def is_available(self) -> bool:
        status = self._generator.get_backend_status()
        return status.get("active_backend") != "none"


# Singleton container
_container: Optional[ServiceContainer] = None


def get_container() -> ServiceContainer:
    """Get or create the singleton service container."""
    global _container
    if _container is None:
        _container = ServiceContainer()
    return _container
