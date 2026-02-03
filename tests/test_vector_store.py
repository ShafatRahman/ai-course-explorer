"""Tests for vector store."""

import tempfile
from pathlib import Path

import pytest

from backend.rag.vector_store import VectorStore
from backend.models import Course, DataSource


@pytest.fixture(scope="module")
def sample_courses():
    """Sample courses for testing."""
    return [
        {
            "course_code": "CSCI0150",
            "title": "Introduction to Object-Oriented Programming",
            "department": "CSCI",
            "description": "Learn Java programming basics",
            "instructor": "John Smith",
            "meeting_times": "MWF 10:00",
            "source": "CAB"
        },
        {
            "course_code": "CSCI1420",
            "title": "Machine Learning",
            "department": "CSCI",
            "description": "Introduction to ML algorithms and neural networks",
            "instructor": "Jane Doe",
            "meeting_times": "TTh 1:00",
            "source": "CAB"
        },
        {
            "course_code": "MATH0100",
            "title": "Calculus I",
            "department": "MATH",
            "description": "Differential calculus and integration",
            "instructor": "Prof. Math",
            "source": "Bulletin"
        },
        {
            "course_code": "PHIL0990",
            "title": "Metaphysics",
            "department": "PHIL",
            "description": "Fundamental questions about reality and existence",
            "instructor": "Dr. Philosophy",
            "source": "Both"
        },
        {
            "course_code": "CSCI1410",
            "title": "Artificial Intelligence",
            "department": "CSCI",
            "description": "AI concepts including search, reasoning, and learning",
            "source": "CAB"
        }
    ]


@pytest.fixture
def vector_store_with_data(sample_courses):
    """Create a vector store with indexed sample data."""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = VectorStore(
            index_path=Path(tmpdir) / "test.faiss",
            metadata_path=Path(tmpdir) / "test_meta.json"
        )
        store.build_index(sample_courses)
        yield store


class TestVectorStoreBuild:
    """Tests for building vector store."""
    
    def test_build_index(self, sample_courses):
        """Test building index from courses."""
        with tempfile.TemporaryDirectory() as tmpdir:
            store = VectorStore(
                index_path=Path(tmpdir) / "test.faiss",
                metadata_path=Path(tmpdir) / "test_meta.json"
            )
            store.build_index(sample_courses)
            
            assert store.index is not None
            assert store.index.ntotal == len(sample_courses)
            assert len(store.courses) == len(sample_courses)
    
    def test_build_index_empty_list(self):
        """Test building index with empty list."""
        with tempfile.TemporaryDirectory() as tmpdir:
            store = VectorStore(
                index_path=Path(tmpdir) / "test.faiss",
                metadata_path=Path(tmpdir) / "test_meta.json"
            )
            store.build_index([])
            
            assert store.index is None or store.index.ntotal == 0


class TestVectorStoreSearch:
    """Tests for searching vector store."""
    
    def test_search_basic(self, vector_store_with_data):
        """Test basic search returns results."""
        results = vector_store_with_data.search("programming courses", top_k=3)
        
        assert len(results) <= 3
        assert all("similarity" in r for r in results)
        assert all(r["similarity"] >= 0 for r in results)
    
    def test_search_returns_relevant_results(self, vector_store_with_data):
        """Test search returns semantically relevant results."""
        results = vector_store_with_data.search("machine learning AI", top_k=2)
        
        # ML and AI courses should be in top results
        course_codes = [r["course_code"] for r in results]
        assert "CSCI1420" in course_codes or "CSCI1410" in course_codes
    
    def test_search_with_department_filter(self, vector_store_with_data):
        """Test search with department filter."""
        results = vector_store_with_data.search(
            "introduction courses",
            top_k=5,
            department="CSCI"
        )
        
        assert all(r["department"] == "CSCI" for r in results)
    
    def test_search_with_source_filter(self, vector_store_with_data):
        """Test search with source filter."""
        results = vector_store_with_data.search(
            "courses",
            top_k=5,
            source="CAB"
        )
        
        for r in results:
            assert r["source"] in ["CAB", "Both"]
    
    def test_search_empty_query(self, vector_store_with_data):
        """Test search with minimal query."""
        results = vector_store_with_data.search("a", top_k=3)
        assert isinstance(results, list)
    
    def test_search_top_k_limit(self, vector_store_with_data):
        """Test that search respects top_k limit."""
        results = vector_store_with_data.search("courses", top_k=2)
        assert len(results) <= 2
    
    def test_search_results_sorted_by_similarity(self, vector_store_with_data):
        """Test that results are sorted by similarity (descending)."""
        results = vector_store_with_data.search("computer science", top_k=5)
        
        if len(results) > 1:
            similarities = [r["similarity"] for r in results]
            assert similarities == sorted(similarities, reverse=True)


class TestVectorStorePersistence:
    """Tests for saving/loading vector store."""
    
    def test_save_and_load(self, sample_courses):
        """Test saving and loading index."""
        with tempfile.TemporaryDirectory() as tmpdir:
            index_path = Path(tmpdir) / "test.faiss"
            metadata_path = Path(tmpdir) / "test_meta.json"
            
            # Build and save
            store1 = VectorStore(index_path=index_path, metadata_path=metadata_path)
            store1.build_index(sample_courses)
            store1.save()
            
            assert index_path.exists()
            assert metadata_path.exists()
            
            # Load in new store
            store2 = VectorStore(index_path=index_path, metadata_path=metadata_path)
            success = store2.load()
            
            assert success is True
            assert store2.index.ntotal == len(sample_courses)
            assert len(store2.courses) == len(sample_courses)
    
    def test_load_nonexistent_returns_false(self):
        """Test loading non-existent index returns False."""
        with tempfile.TemporaryDirectory() as tmpdir:
            store = VectorStore(
                index_path=Path(tmpdir) / "nonexistent.faiss",
                metadata_path=Path(tmpdir) / "nonexistent.json"
            )
            success = store.load()
            assert success is False
    
    def test_search_after_load(self, sample_courses):
        """Test that search works after loading."""
        with tempfile.TemporaryDirectory() as tmpdir:
            index_path = Path(tmpdir) / "test.faiss"
            metadata_path = Path(tmpdir) / "test_meta.json"
            
            # Build and save
            store1 = VectorStore(index_path=index_path, metadata_path=metadata_path)
            store1.build_index(sample_courses)
            store1.save()
            
            # Load and search
            store2 = VectorStore(index_path=index_path, metadata_path=metadata_path)
            store2.load()
            
            results = store2.search("machine learning", top_k=2)
            assert len(results) > 0


class TestVectorStoreUtilities:
    """Tests for vector store utility methods."""
    
    def test_get_course_by_code(self, vector_store_with_data):
        """Test getting course by code."""
        course = vector_store_with_data.get_course_by_code("CSCI0150")
        
        assert course is not None
        assert course["course_code"] == "CSCI0150"
        assert course["title"] == "Introduction to Object-Oriented Programming"
    
    def test_get_course_by_code_case_insensitive(self, vector_store_with_data):
        """Test that course lookup is case-insensitive."""
        course = vector_store_with_data.get_course_by_code("csci0150")
        assert course is not None
    
    def test_get_course_by_code_with_spaces(self, vector_store_with_data):
        """Test that course lookup handles spaces."""
        course = vector_store_with_data.get_course_by_code("CSCI 0150")
        assert course is not None
    
    def test_get_course_by_code_not_found(self, vector_store_with_data):
        """Test getting non-existent course returns None."""
        course = vector_store_with_data.get_course_by_code("FAKE9999")
        assert course is None
    
    def test_get_departments(self, vector_store_with_data):
        """Test getting list of departments."""
        departments = vector_store_with_data.get_departments()
        
        assert isinstance(departments, list)
        assert "CSCI" in departments
        assert "MATH" in departments
        assert "PHIL" in departments
        assert departments == sorted(departments)
    
    def test_get_stats(self, vector_store_with_data):
        """Test getting index statistics."""
        stats = vector_store_with_data.get_stats()
        
        assert stats["total_courses"] == 5
        assert stats["index_size"] == 5
        assert "sources" in stats
        assert "CAB" in stats["sources"]
