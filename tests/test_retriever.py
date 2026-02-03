"""Tests for hybrid retriever."""

import tempfile
from pathlib import Path

import pytest

from backend.rag.retriever import HybridRetriever
from backend.rag.vector_store import VectorStore


@pytest.fixture(scope="module")
def sample_courses():
    """Sample courses for testing."""
    return [
        {
            "course_code": "CSCI0150",
            "title": "Introduction to Object-Oriented Programming and Computer Science",
            "department": "CSCI",
            "description": "Learn programming fundamentals using Java including objects, classes, inheritance",
            "instructor": "John Smith",
            "meeting_times": "MWF 10:00-10:50am",
            "source": "CAB"
        },
        {
            "course_code": "CSCI1420",
            "title": "Machine Learning",
            "department": "CSCI",
            "description": "Introduction to machine learning including supervised learning, neural networks, deep learning",
            "instructor": "Jane AI",
            "meeting_times": "TTh 1:00-2:20pm",
            "source": "CAB"
        },
        {
            "course_code": "CSCI1410",
            "title": "Artificial Intelligence",
            "department": "CSCI",
            "description": "AI fundamentals including search algorithms, knowledge representation, reasoning",
            "instructor": "Prof. Robot",
            "meeting_times": "TTh 10:30-11:50am",
            "source": "Bulletin"
        },
        {
            "course_code": "MATH0520",
            "title": "Linear Algebra",
            "department": "MATH",
            "description": "Vectors, matrices, linear transformations, eigenvalues",
            "instructor": "Dr. Matrix",
            "source": "Bulletin"
        },
        {
            "course_code": "PHIL0990",
            "title": "Metaphysics",
            "department": "PHIL",
            "description": "Fundamental questions about reality, existence, and the nature of being",
            "source": "Both"
        }
    ]


@pytest.fixture
def retriever_with_data(sample_courses):
    """Create retriever with indexed data."""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = VectorStore(
            index_path=Path(tmpdir) / "test.faiss",
            metadata_path=Path(tmpdir) / "test_meta.json"
        )
        store.build_index(sample_courses)
        
        retriever = HybridRetriever(vector_store=store, alpha=0.7)
        yield retriever


class TestHybridRetrieverSearch:
    """Tests for hybrid search functionality."""
    
    def test_search_returns_results(self, retriever_with_data):
        """Test that search returns results."""
        results = retriever_with_data.search("programming courses", top_k=3)
        
        assert len(results) > 0
        assert len(results) <= 3
    
    def test_search_includes_similarity(self, retriever_with_data):
        """Test that results include similarity scores."""
        results = retriever_with_data.search("machine learning", top_k=2)
        
        for result in results:
            assert "similarity" in result
            assert result["similarity"] >= 0
    
    def test_search_semantic_relevance(self, retriever_with_data):
        """Test semantic search finds relevant results."""
        results = retriever_with_data.search("neural networks deep learning", top_k=2)
        
        # ML course should rank high for neural network query
        course_codes = [r["course_code"] for r in results]
        assert "CSCI1420" in course_codes
    
    def test_search_keyword_relevance(self, retriever_with_data):
        """Test keyword search component."""
        # Search for exact instructor name
        results = retriever_with_data.search("Jane AI instructor", top_k=3)
        
        # Should find the ML course
        course_codes = [r["course_code"] for r in results]
        assert "CSCI1420" in course_codes
    
    def test_search_with_department_filter(self, retriever_with_data):
        """Test filtering by department."""
        results = retriever_with_data.search(
            "introduction courses",
            top_k=5,
            department="CSCI"
        )
        
        assert all(r["department"] == "CSCI" for r in results)
    
    def test_search_with_source_filter(self, retriever_with_data):
        """Test filtering by source."""
        results = retriever_with_data.search(
            "courses",
            top_k=5,
            source="CAB"
        )
        
        for r in results:
            assert r["source"] in ["CAB", "Both"]
    
    def test_search_custom_alpha(self, retriever_with_data):
        """Test search with custom alpha value."""
        # Pure semantic search
        results_semantic = retriever_with_data.search(
            "AI machine learning",
            top_k=3,
            alpha=1.0
        )
        
        # Pure keyword search
        results_keyword = retriever_with_data.search(
            "AI machine learning",
            top_k=3,
            alpha=0.0
        )
        
        # Both should return results
        assert len(results_semantic) > 0
        assert len(results_keyword) > 0


class TestHybridRetrieverSimilarCourses:
    """Tests for finding similar courses."""
    
    def test_search_similar_to_course(self, retriever_with_data):
        """Test finding courses similar to a given course."""
        results = retriever_with_data.search_similar_to_course(
            "CSCI1420",  # Machine Learning
            top_k=3
        )
        
        # AI course should be similar to ML course
        course_codes = [r["course_code"] for r in results]
        assert "CSCI1410" in course_codes
    
    def test_similar_courses_excludes_self(self, retriever_with_data):
        """Test that similar courses excludes the source course."""
        results = retriever_with_data.search_similar_to_course(
            "CSCI1420",
            top_k=5,
            exclude_self=True
        )
        
        course_codes = [r["course_code"] for r in results]
        assert "CSCI1420" not in course_codes
    
    def test_similar_courses_with_filter(self, retriever_with_data):
        """Test similar courses with department filter."""
        results = retriever_with_data.search_similar_to_course(
            "CSCI1420",
            top_k=5,
            source="Bulletin"
        )
        
        for r in results:
            assert r["source"] in ["Bulletin", "Both"]
    
    def test_similar_courses_nonexistent(self, retriever_with_data):
        """Test similar courses for non-existent course."""
        results = retriever_with_data.search_similar_to_course(
            "FAKE9999",
            top_k=3
        )
        
        assert results == []


class TestContextFormatting:
    """Tests for context formatting."""
    
    def test_format_context_basic(self, retriever_with_data):
        """Test formatting courses as context."""
        results = retriever_with_data.search("programming", top_k=2)
        context = retriever_with_data.format_context(results)
        
        assert isinstance(context, str)
        assert len(context) > 0
    
    def test_format_context_includes_metadata(self, retriever_with_data):
        """Test that formatted context includes key metadata."""
        results = retriever_with_data.search("CSCI0150", top_k=1)
        context = retriever_with_data.format_context(results)
        
        assert "CSCI0150" in context
        assert "Department:" in context
        assert "Relevance Score:" in context
    
    def test_format_context_empty_list(self, retriever_with_data):
        """Test formatting empty results."""
        context = retriever_with_data.format_context([])
        assert "No relevant courses found" in context
    
    def test_format_context_respects_max(self, retriever_with_data):
        """Test that format_context respects max_courses limit."""
        results = retriever_with_data.search("courses", top_k=10)
        context = retriever_with_data.format_context(results, max_courses=2)
        
        # Should only have 2 numbered entries
        assert context.count("1.") == 1
        assert context.count("2.") == 1
        assert context.count("3.") == 0
