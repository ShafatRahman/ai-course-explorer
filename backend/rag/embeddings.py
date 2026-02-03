"""
Embedding model for generating semantic representations of course data.

Uses sentence-transformers with the all-MiniLM-L6-v2 model for:
- Free, open-source operation
- Good quality/speed tradeoff
- 384-dimensional embeddings
"""

import logging
from typing import Union

import numpy as np
from sentence_transformers import SentenceTransformer

from ..config import EMBEDDING_MODEL, EMBEDDING_DIMENSION

logger = logging.getLogger(__name__)


class EmbeddingModel:
    """Wrapper for sentence-transformers embedding model."""

    def __init__(self, model_name: str = EMBEDDING_MODEL):
        """
        Initialize the embedding model.

        Args:
            model_name: Name of the sentence-transformers model to use
        """
        self.model_name = model_name
        self._model = None
        self.dimension = EMBEDDING_DIMENSION

    @property
    def model(self) -> SentenceTransformer:
        """Lazy load the model."""
        if self._model is None:
            logger.info(f"Loading embedding model: {self.model_name}")
            self._model = SentenceTransformer(self.model_name)
            # Update dimension based on actual model
            self.dimension = self._model.get_sentence_embedding_dimension()
            logger.info(f"Model loaded. Embedding dimension: {self.dimension}")
        return self._model

    def embed_text(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text.

        Args:
            text: Text to embed

        Returns:
            Numpy array of shape (dimension,)
        """
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding.astype(np.float32)

    def embed_texts(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of texts to embed
            batch_size: Batch size for encoding

        Returns:
            Numpy array of shape (num_texts, dimension)
        """
        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            convert_to_numpy=True,
            show_progress_bar=len(texts) > 100
        )
        return embeddings.astype(np.float32)

    def embed_course(self, course: dict) -> np.ndarray:
        """
        Generate embedding for a course record.

        Combines relevant fields into a single text for embedding.

        Args:
            course: Course dictionary

        Returns:
            Numpy array of shape (dimension,)
        """
        # Combine relevant fields for embedding
        text_parts = []

        if course.get('title'):
            text_parts.append(course['title'])

        if course.get('department'):
            text_parts.append(f"Department: {course['department']}")

        if course.get('description'):
            text_parts.append(course['description'])

        if course.get('instructor'):
            text_parts.append(f"Instructor: {course['instructor']}")

        if course.get('prerequisites'):
            text_parts.append(f"Prerequisites: {course['prerequisites']}")

        text = " ".join(text_parts)
        return self.embed_text(text)

    def embed_courses(self, courses: list[dict], batch_size: int = 32) -> np.ndarray:
        """
        Generate embeddings for multiple course records.

        Args:
            courses: List of course dictionaries
            batch_size: Batch size for encoding

        Returns:
            Numpy array of shape (num_courses, dimension)
        """
        texts = []
        for course in courses:
            text_parts = []

            if course.get('title'):
                text_parts.append(course['title'])

            if course.get('department'):
                text_parts.append(f"Department: {course['department']}")

            if course.get('description'):
                text_parts.append(course['description'])

            if course.get('instructor'):
                text_parts.append(f"Instructor: {course['instructor']}")

            if course.get('prerequisites'):
                text_parts.append(f"Prerequisites: {course['prerequisites']}")

            texts.append(" ".join(text_parts))

        return self.embed_texts(texts, batch_size=batch_size)


# Singleton instance for reuse
_embedding_model: EmbeddingModel | None = None


def get_embedding_model() -> EmbeddingModel:
    """Get or create the singleton embedding model instance."""
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = EmbeddingModel()
    return _embedding_model
