"""
Hybrid Retriever combining semantic and keyword search.

Features:
- Semantic search using FAISS vector store
- Keyword/fuzzy matching using BM25
- Configurable weighting between semantic and keyword scores
- Metadata filtering (department, source)
"""

import logging
import re
from typing import Optional

import numpy as np
from rank_bm25 import BM25Okapi

from ..config import HYBRID_ALPHA, DEFAULT_TOP_K
from .vector_store import VectorStore, get_vector_store
from .embeddings import EmbeddingModel, get_embedding_model

logger = logging.getLogger(__name__)


class HybridRetriever:
    """Hybrid retriever combining semantic and keyword search."""

    def __init__(
        self,
        vector_store: Optional[VectorStore] = None,
        embedding_model: Optional[EmbeddingModel] = None,
        alpha: float = HYBRID_ALPHA
    ):
        """
        Initialize the hybrid retriever.

        Args:
            vector_store: Vector store for semantic search
            embedding_model: Embedding model
            alpha: Weight for semantic search (0-1). Keyword weight = 1 - alpha
        """
        self.vector_store = vector_store or get_vector_store()
        self.embedding_model = embedding_model or get_embedding_model()
        self.alpha = alpha

        # BM25 index for keyword search
        self._bm25: Optional[BM25Okapi] = None
        self._tokenized_corpus: list[list[str]] = []

    def _build_bm25_index(self):
        """Build BM25 index from course data."""
        if not self.vector_store.courses:
            return

        logger.info("Building BM25 index...")
        self._tokenized_corpus = []

        for course in self.vector_store.courses:
            # Combine searchable fields
            text_parts = [
                course.get('course_code', ''),
                course.get('title', ''),
                course.get('description', ''),
                course.get('department', ''),
                course.get('instructor', '') or '',
                course.get('prerequisites', '') or ''
            ]
            text = ' '.join(text_parts).lower()

            # Tokenize
            tokens = self._tokenize(text)
            self._tokenized_corpus.append(tokens)

        self._bm25 = BM25Okapi(self._tokenized_corpus)
        logger.info(f"BM25 index built with {len(self._tokenized_corpus)} documents")

    def _tokenize(self, text: str) -> list[str]:
        """Tokenize text for BM25."""
        # Simple tokenization: lowercase, alphanumeric words
        text = text.lower()
        tokens = re.findall(r'\b[a-z0-9]+\b', text)
        return tokens

    def _ensure_bm25_index(self):
        """Ensure BM25 index is built."""
        if self._bm25 is None or len(self._tokenized_corpus) != len(self.vector_store.courses):
            self._build_bm25_index()

    def search(
        self,
        query: str,
        top_k: int = DEFAULT_TOP_K,
        department: Optional[str] = None,
        source: Optional[str] = None,
        alpha: Optional[float] = None,
        apply_time_filter: bool = True
    ) -> list[dict]:
        """
        Perform hybrid search combining semantic and keyword matching.

        Args:
            query: Search query text
            top_k: Number of results to return
            department: Optional department filter
            source: Optional source filter ("CAB", "Bulletin", "Both", "All")
            alpha: Optional override for semantic/keyword weight
            apply_time_filter: Whether to parse and apply time filters from query

        Returns:
            List of course dictionaries with similarity scores
        """
        if not self.vector_store.courses:
            logger.warning("No courses in vector store")
            return []

        alpha = alpha if alpha is not None else self.alpha
        
        # Parse time filter from query (e.g., "Fridays after 3pm")
        time_filter = None
        if apply_time_filter:
            try:
                from ..utils.time_parser import parse_time_query
                time_filter = parse_time_query(query)
                if time_filter:
                    logger.info(f"Detected time filter: days={time_filter.days}, after={time_filter.after_time}, before={time_filter.before_time}")
            except ImportError:
                pass  # Time parser not available

        # Get semantic search results (retrieve more if time filtering)
        retrieve_k = top_k * 5 if time_filter else top_k * 3
        semantic_results = self._semantic_search(query, retrieve_k, department, source)

        # Get keyword search results
        keyword_results = self._keyword_search(query, retrieve_k, department, source)

        # Combine results using reciprocal rank fusion or weighted scoring
        combined = self._combine_results(semantic_results, keyword_results, alpha, top_k * 3 if time_filter else top_k)
        
        # Apply time filter if detected
        if time_filter and combined:
            try:
                from ..utils.time_parser import filter_by_time
                pre_filter_count = len(combined)
                combined = filter_by_time(combined, time_filter)
                logger.info(f"Time filter: {pre_filter_count} -> {len(combined)} courses")
            except ImportError:
                pass

        return combined[:top_k]

    def _semantic_search(
        self,
        query: str,
        top_k: int,
        department: Optional[str] = None,
        source: Optional[str] = None
    ) -> list[dict]:
        """Perform semantic search using vector store."""
        return self.vector_store.search(query, top_k, department, source)

    def _keyword_search(
        self,
        query: str,
        top_k: int,
        department: Optional[str] = None,
        source: Optional[str] = None
    ) -> list[dict]:
        """Perform keyword search using BM25."""
        self._ensure_bm25_index()

        if self._bm25 is None:
            return []

        # Tokenize query
        query_tokens = self._tokenize(query)
        if not query_tokens:
            return []

        # Get BM25 scores
        scores = self._bm25.get_scores(query_tokens)

        # Get indices sorted by score
        sorted_indices = np.argsort(scores)[::-1]

        # Collect results with filtering
        results = []
        max_score = max(scores) if max(scores) > 0 else 1

        for idx in sorted_indices:
            if scores[idx] <= 0:
                break

            course = self.vector_store.courses[idx].copy()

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

            # Normalize score to 0-1 range
            course['bm25_score'] = float(scores[idx] / max_score)
            course['similarity'] = course['bm25_score']
            results.append(course)

            if len(results) >= top_k:
                break

        return results

    def _combine_results(
        self,
        semantic_results: list[dict],
        keyword_results: list[dict],
        alpha: float,
        top_k: int
    ) -> list[dict]:
        """
        Combine semantic and keyword results using weighted scoring.

        Args:
            semantic_results: Results from semantic search
            keyword_results: Results from keyword search
            alpha: Weight for semantic scores
            top_k: Number of results to return

        Returns:
            Combined and re-ranked results
        """
        # Create score maps by course code
        course_scores: dict[str, dict] = {}

        # Process semantic results
        for i, result in enumerate(semantic_results):
            code = result['course_code']
            semantic_score = result.get('similarity', 0)
            # Also consider rank-based score
            rank_score = 1.0 / (i + 1)

            if code not in course_scores:
                course_scores[code] = {
                    'course': result,
                    'semantic_score': semantic_score,
                    'semantic_rank': rank_score,
                    'keyword_score': 0,
                    'keyword_rank': 0
                }
            else:
                course_scores[code]['semantic_score'] = semantic_score
                course_scores[code]['semantic_rank'] = rank_score

        # Process keyword results
        for i, result in enumerate(keyword_results):
            code = result['course_code']
            keyword_score = result.get('bm25_score', result.get('similarity', 0))
            rank_score = 1.0 / (i + 1)

            if code not in course_scores:
                course_scores[code] = {
                    'course': result,
                    'semantic_score': 0,
                    'semantic_rank': 0,
                    'keyword_score': keyword_score,
                    'keyword_rank': rank_score
                }
            else:
                course_scores[code]['keyword_score'] = keyword_score
                course_scores[code]['keyword_rank'] = rank_score

        # Calculate combined scores
        results = []
        for code, data in course_scores.items():
            # Weighted combination of scores
            combined_score = (
                alpha * data['semantic_score'] +
                (1 - alpha) * data['keyword_score']
            )

            # Boost if found in both searches (reciprocal rank fusion style)
            if data['semantic_rank'] > 0 and data['keyword_rank'] > 0:
                combined_score += 0.1 * (data['semantic_rank'] + data['keyword_rank'])

            # Cap score at 1.0 (100%)
            combined_score = min(combined_score, 1.0)

            course = data['course'].copy()
            course['similarity'] = combined_score
            course['semantic_score'] = min(data['semantic_score'], 1.0)
            course['keyword_score'] = min(data['keyword_score'], 1.0)
            results.append(course)

        # Sort by combined score
        results.sort(key=lambda x: x['similarity'], reverse=True)

        return results[:top_k]

    def search_similar_to_course(
        self,
        course_code: str,
        top_k: int = DEFAULT_TOP_K,
        department: Optional[str] = None,
        source: Optional[str] = None,
        exclude_self: bool = True
    ) -> list[dict]:
        """
        Find courses similar to a given course.

        Args:
            course_code: Course code to find similar courses to
            top_k: Number of results to return
            department: Optional department filter
            source: Optional source filter
            exclude_self: Whether to exclude the source course from results

        Returns:
            List of similar courses
        """
        # Get the source course
        source_course = self.vector_store.get_course_by_code(course_code)
        if not source_course:
            logger.warning(f"Course not found: {course_code}")
            return []

        # Use the course text as the query
        query_parts = [
            source_course.get('title', ''),
            source_course.get('description', '')
        ]
        query = ' '.join(query_parts)

        # Search
        results = self.search(query, top_k + (1 if exclude_self else 0), department, source)

        # Optionally exclude the source course
        if exclude_self:
            results = [r for r in results if r['course_code'] != course_code.upper().replace(' ', '')]

        return results[:top_k]

    def format_context(self, courses: list[dict], max_courses: int = 5) -> str:
        """
        Format retrieved courses as context for LLM.

        Args:
            courses: List of course dictionaries
            max_courses: Maximum number of courses to include

        Returns:
            Formatted context string
        """
        if not courses:
            return "No relevant courses found."

        context_parts = []
        for i, course in enumerate(courses[:max_courses], 1):
            parts = [f"{i}. {course['course_code']}: {course.get('title', 'Untitled')}"]

            if course.get('department'):
                parts.append(f"   Department: {course['department']}")

            if course.get('instructor'):
                parts.append(f"   Instructor: {course['instructor']}")

            if course.get('meeting_times'):
                parts.append(f"   Meeting Times: {course['meeting_times']}")

            if course.get('prerequisites'):
                parts.append(f"   Prerequisites: {course['prerequisites']}")

            if course.get('description'):
                desc = course['description'][:300]
                if len(course['description']) > 300:
                    desc += "..."
                parts.append(f"   Description: {desc}")

            parts.append(f"   Source: {course.get('source', 'Unknown')}")
            parts.append(f"   Relevance Score: {course.get('similarity', 0):.3f}")

            context_parts.append('\n'.join(parts))

        return '\n\n'.join(context_parts)


# Singleton instance
_retriever: HybridRetriever | None = None


def get_retriever() -> HybridRetriever:
    """Get or create the singleton retriever instance."""
    global _retriever
    if _retriever is None:
        _retriever = HybridRetriever()
    return _retriever
