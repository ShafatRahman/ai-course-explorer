"""
FAISS Vector Store for semantic search over course embeddings.

Features:
- Efficient similarity search using FAISS
- Metadata storage for filtering
- Persistence to disk
"""

import json
import logging
from pathlib import Path
from typing import Optional

import faiss
import numpy as np

from ..config import FAISS_INDEX_FILE, METADATA_FILE, EMBEDDING_DIMENSION
from .embeddings import EmbeddingModel, get_embedding_model

logger = logging.getLogger(__name__)


class VectorStore:
    """FAISS-based vector store for course embeddings."""

    def __init__(
        self,
        index_path: Optional[Path] = None,
        metadata_path: Optional[Path] = None,
        embedding_model: Optional[EmbeddingModel] = None
    ):
        """
        Initialize the vector store.

        Args:
            index_path: Path to save/load FAISS index
            metadata_path: Path to save/load metadata
            embedding_model: Embedding model to use
        """
        self.index_path = index_path or FAISS_INDEX_FILE
        self.metadata_path = metadata_path or METADATA_FILE
        self.embedding_model = embedding_model or get_embedding_model()

        self.index: Optional[faiss.IndexFlatIP] = None
        self.courses: list[dict] = []
        self.dimension = EMBEDDING_DIMENSION

    def build_index(self, courses: list[dict]):
        """
        Build the FAISS index from course data.

        Args:
            courses: List of course dictionaries
        """
        if not courses:
            logger.warning("No courses provided to build index")
            return

        logger.info(f"Building index for {len(courses)} courses...")

        # Store courses for retrieval
        self.courses = courses

        # Generate embeddings
        embeddings = self.embedding_model.embed_courses(courses)
        self.dimension = embeddings.shape[1]

        # Normalize embeddings for cosine similarity (using inner product index)
        faiss.normalize_L2(embeddings)

        # Create FAISS index (Inner Product = cosine similarity for normalized vectors)
        self.index = faiss.IndexFlatIP(self.dimension)
        self.index.add(embeddings)

        logger.info(f"Index built with {self.index.ntotal} vectors")

    def save(self):
        """Save the index and metadata to disk."""
        if self.index is None:
            logger.warning("No index to save")
            return

        # Ensure directories exist
        Path(self.index_path).parent.mkdir(parents=True, exist_ok=True)

        # Save FAISS index
        faiss.write_index(self.index, str(self.index_path))
        logger.info(f"Saved FAISS index to {self.index_path}")

        # Save metadata (courses)
        with open(self.metadata_path, 'w', encoding='utf-8') as f:
            json.dump(self.courses, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved metadata to {self.metadata_path}")

    def load(self) -> bool:
        """
        Load the index and metadata from disk.

        Returns:
            True if loaded successfully, False otherwise
        """
        if not Path(self.index_path).exists():
            logger.warning(f"Index file not found: {self.index_path}")
            return False

        if not Path(self.metadata_path).exists():
            logger.warning(f"Metadata file not found: {self.metadata_path}")
            return False

        try:
            # Load FAISS index
            self.index = faiss.read_index(str(self.index_path))
            self.dimension = self.index.d
            logger.info(f"Loaded FAISS index with {self.index.ntotal} vectors")

            # Load metadata
            with open(self.metadata_path, 'r', encoding='utf-8') as f:
                self.courses = json.load(f)
            logger.info(f"Loaded {len(self.courses)} course records")

            return True
        except Exception as e:
            logger.error(f"Error loading index: {e}")
            return False

    def search(
        self,
        query: str,
        top_k: int = 5,
        department: Optional[str] = None,
        source: Optional[str] = None
    ) -> list[dict]:
        """
        Search for similar courses.

        Args:
            query: Search query text
            top_k: Number of results to return
            department: Optional department filter
            source: Optional source filter ("CAB", "Bulletin", or "Both")

        Returns:
            List of course dictionaries with similarity scores
        """
        if self.index is None or self.index.ntotal == 0:
            logger.warning("Index is empty or not loaded")
            return []

        # Generate query embedding
        query_embedding = self.embedding_model.embed_text(query)
        faiss.normalize_L2(query_embedding.reshape(1, -1))

        # Determine how many to retrieve (more if filtering)
        search_k = min(top_k * 10 if (department or source) else top_k * 2, self.index.ntotal)

        # Search
        scores, indices = self.index.search(query_embedding.reshape(1, -1), search_k)

        # Collect results with filtering
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.courses):
                continue

            course = self.courses[idx].copy()

            # Apply filters
            if department and course.get('department', '').upper() != department.upper():
                continue
            if source and source.lower() != 'all':
                course_source = course.get('source', '').lower()
                if source.lower() == 'both':
                    if course_source != 'both':
                        continue
                elif course_source != source.lower() and course_source != 'both':
                    continue

            # Add similarity score
            course['similarity'] = float(score)
            results.append(course)

            if len(results) >= top_k:
                break

        return results

    def search_by_embedding(
        self,
        embedding: np.ndarray,
        top_k: int = 5,
        department: Optional[str] = None,
        source: Optional[str] = None
    ) -> list[dict]:
        """
        Search using a pre-computed embedding.

        Args:
            embedding: Query embedding vector
            top_k: Number of results to return
            department: Optional department filter
            source: Optional source filter

        Returns:
            List of course dictionaries with similarity scores
        """
        if self.index is None or self.index.ntotal == 0:
            return []

        # Normalize embedding
        embedding = embedding.copy().reshape(1, -1)
        faiss.normalize_L2(embedding)

        # Search
        search_k = min(top_k * 10 if (department or source) else top_k * 2, self.index.ntotal)
        scores, indices = self.index.search(embedding, search_k)

        # Collect results with filtering
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.courses):
                continue

            course = self.courses[idx].copy()

            # Apply filters
            if department and course.get('department', '').upper() != department.upper():
                continue
            if source and source.lower() != 'all':
                course_source = course.get('source', '').lower()
                if source.lower() != course_source and course_source != 'both':
                    continue

            course['similarity'] = float(score)
            results.append(course)

            if len(results) >= top_k:
                break

        return results

    def get_course_by_code(self, course_code: str) -> Optional[dict]:
        """
        Get a course by its code.

        Args:
            course_code: Course code to look up

        Returns:
            Course dictionary or None if not found
        """
        normalized_code = course_code.upper().replace(' ', '')
        for course in self.courses:
            if course.get('course_code', '').upper().replace(' ', '') == normalized_code:
                return course.copy()
        return None

    def get_departments(self) -> list[str]:
        """Get list of all unique departments."""
        departments = set()
        for course in self.courses:
            if course.get('department'):
                departments.add(course['department'])
        return sorted(departments)

    def get_stats(self) -> dict:
        """Get statistics about the vector store."""
        if not self.courses:
            return {"total_courses": 0}

        sources = {}
        departments = set()

        for course in self.courses:
            source = course.get('source', 'Unknown')
            sources[source] = sources.get(source, 0) + 1
            if course.get('department'):
                departments.add(course['department'])

        return {
            "total_courses": len(self.courses),
            "sources": sources,
            "departments": len(departments),
            "index_size": self.index.ntotal if self.index else 0
        }


# Singleton instance
_vector_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    """Get or create the singleton vector store instance."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
        # Try to load existing index
        if not _vector_store.load():
            logger.info("No existing index found. Will need to build from data.")
    return _vector_store
