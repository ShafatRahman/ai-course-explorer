"""
Search Service - handles course search operations.

Single Responsibility: Coordinating search across semantic and keyword methods.
"""

import logging
from typing import Optional

from ..interfaces import Embedder, VectorIndex, TextGenerator

logger = logging.getLogger(__name__)


class SearchService:
    """
    Service for course search operations.
    
    Responsibilities (SRP):
    - Coordinating semantic and keyword search
    - Merging and ranking results
    - Generating answers from context
    
    Dependencies are injected (DIP), not created internally.
    """
    
    def __init__(
        self,
        embedder: Optional[Embedder] = None,
        vector_index: Optional[VectorIndex] = None,
        generator: Optional[TextGenerator] = None,
        alpha: float = 0.7
    ):
        """
        Initialize search service with dependencies.
        
        Args:
            embedder: Text embedding model
            vector_index: Vector similarity index
            generator: Text generator for answers
            alpha: Weight for semantic vs keyword search (0-1)
        """
        self._embedder = embedder
        self._vector_index = vector_index
        self._generator = generator
        self._alpha = alpha
        
        # Course data for metadata lookup
        self._courses: dict[str, dict] = {}
        self._bm25_index = None
    
    def set_embedder(self, embedder: Embedder) -> None:
        """Set the embedding model."""
        self._embedder = embedder
    
    def set_vector_index(self, index: VectorIndex) -> None:
        """Set the vector index."""
        self._vector_index = index
    
    def set_generator(self, generator: TextGenerator) -> None:
        """Set the text generator."""
        self._generator = generator
    
    def index_courses(self, courses: list[dict]) -> int:
        """
        Index courses for search.
        
        Args:
            courses: List of course dictionaries
        
        Returns:
            Number of courses indexed
        """
        if not self._embedder or not self._vector_index:
            logger.warning("Embedder or vector index not configured")
            return 0
        
        # Store course data
        self._courses = {c["course_code"]: c for c in courses}
        
        # Generate embeddings
        texts = [self._get_searchable_text(c) for c in courses]
        ids = [c["course_code"] for c in courses]
        
        embeddings = self._embedder.embed_batch(texts)
        
        # Add to index
        self._vector_index.add(embeddings, ids)
        
        # Build BM25 index for keyword search
        self._build_bm25_index(courses)
        
        logger.info(f"Indexed {len(courses)} courses")
        return len(courses)
    
    def _get_searchable_text(self, course: dict) -> str:
        """Get combined searchable text for a course."""
        parts = [
            course.get("title", ""),
            f"Department: {course.get('department', '')}",
            course.get("description", ""),
        ]
        if course.get("instructor"):
            parts.append(f"Instructor: {course['instructor']}")
        return " ".join(parts)
    
    def _build_bm25_index(self, courses: list[dict]) -> None:
        """Build BM25 index for keyword search."""
        try:
            from rank_bm25 import BM25Okapi
            import re
            
            def tokenize(text: str) -> list[str]:
                return re.findall(r'\b[a-z0-9]+\b', text.lower())
            
            corpus = [tokenize(self._get_searchable_text(c)) for c in courses]
            self._bm25_index = BM25Okapi(corpus)
            self._bm25_courses = courses
            
        except ImportError:
            logger.warning("rank_bm25 not installed, keyword search disabled")
            self._bm25_index = None
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        department: Optional[str] = None,
        source: Optional[str] = None
    ) -> list[dict]:
        """
        Search for courses using hybrid search.
        
        Args:
            query: Search query
            top_k: Number of results
            department: Optional department filter
            source: Optional source filter
        
        Returns:
            List of course results with similarity scores
        """
        if not self._embedder or not self._vector_index:
            return []
        
        # Semantic search
        semantic_results = self._semantic_search(query, top_k * 3)
        
        # Keyword search
        keyword_results = self._keyword_search(query, top_k * 3)
        
        # Merge results
        merged = self._merge_results(semantic_results, keyword_results, top_k * 2)
        
        # Apply filters
        filtered = self._apply_filters(merged, department, source)
        
        return filtered[:top_k]
    
    def _semantic_search(self, query: str, top_k: int) -> list[tuple[str, float]]:
        """Perform semantic search."""
        if not self._embedder or not self._vector_index:
            return []
        
        query_embedding = self._embedder.embed(query)
        results = self._vector_index.search(query_embedding, top_k)
        return results
    
    def _keyword_search(self, query: str, top_k: int) -> list[tuple[str, float]]:
        """Perform keyword search using BM25."""
        if not self._bm25_index:
            return []
        
        import re
        tokens = re.findall(r'\b[a-z0-9]+\b', query.lower())
        if not tokens:
            return []
        
        scores = self._bm25_index.get_scores(tokens)
        max_score = max(scores) if max(scores) > 0 else 1
        
        # Normalize and sort
        results = []
        for i, score in enumerate(scores):
            if score > 0:
                course_code = self._bm25_courses[i]["course_code"]
                normalized_score = score / max_score
                results.append((course_code, normalized_score))
        
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]
    
    def _merge_results(
        self,
        semantic: list[tuple[str, float]],
        keyword: list[tuple[str, float]],
        top_k: int
    ) -> list[dict]:
        """Merge semantic and keyword results."""
        scores: dict[str, dict] = {}
        
        # Process semantic results
        for code, score in semantic:
            if code not in scores:
                scores[code] = {"semantic": 0, "keyword": 0}
            scores[code]["semantic"] = score
        
        # Process keyword results
        for code, score in keyword:
            if code not in scores:
                scores[code] = {"semantic": 0, "keyword": 0}
            scores[code]["keyword"] = score
        
        # Calculate combined scores
        results = []
        for code, s in scores.items():
            combined = self._alpha * s["semantic"] + (1 - self._alpha) * s["keyword"]
            
            # Boost if found in both
            if s["semantic"] > 0 and s["keyword"] > 0:
                combined += 0.1
            
            course = self._courses.get(code, {}).copy()
            course["similarity"] = combined
            course["semantic_score"] = s["semantic"]
            course["keyword_score"] = s["keyword"]
            results.append(course)
        
        results.sort(key=lambda x: x["similarity"], reverse=True)
        return results[:top_k]
    
    def _apply_filters(
        self,
        results: list[dict],
        department: Optional[str],
        source: Optional[str]
    ) -> list[dict]:
        """Apply department and source filters."""
        filtered = results
        
        if department and department.lower() != "all":
            filtered = [
                r for r in filtered
                if r.get("department", "").upper() == department.upper()
            ]
        
        if source and source.lower() != "all":
            filtered = [
                r for r in filtered
                if r.get("source", "").lower() == source.lower()
                or r.get("source", "").lower() == "both"
            ]
        
        return filtered
    
    def generate_answer(self, query: str, courses: list[dict]) -> str:
        """
        Generate an answer from retrieved courses.
        
        Args:
            query: User query
            courses: Retrieved courses
        
        Returns:
            Generated answer
        """
        if not courses:
            return f"I couldn't find any courses matching your query: '{query}'"
        
        context = self._format_context(courses)
        
        if self._generator and self._generator.is_available():
            return self._generator.generate(f"Question: {query}\n\nContext: {context}")
        
        return f"Based on your query, here are the relevant courses:\n\n{context}"
    
    def _format_context(self, courses: list[dict], max_courses: int = 5) -> str:
        """Format courses as context string."""
        lines = []
        for i, course in enumerate(courses[:max_courses], 1):
            lines.append(f"{i}. {course['course_code']}: {course.get('title', '')}")
            if course.get("description"):
                lines.append(f"   {course['description'][:200]}...")
        return "\n".join(lines)
