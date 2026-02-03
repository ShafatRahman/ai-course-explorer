"""Tests for data models."""

import pytest
from backend.models import Course, DataSource, CourseSearchResult, QueryRequest


class TestCourse:
    """Tests for the Course model."""
    
    def test_create_course_with_required_fields(self):
        """Test creating a course with only required fields."""
        course = Course(
            course_code="CSCI0150",
            title="Intro to CS",
            department="CSCI"
        )
        assert course.course_code == "CSCI0150"
        assert course.title == "Intro to CS"
        assert course.department == "CSCI"
        assert course.source == DataSource.UNKNOWN
    
    def test_course_code_normalization(self):
        """Test that course codes are normalized to uppercase without spaces."""
        course = Course(
            course_code="csci 0150",
            title="Test",
            department="csci"
        )
        assert course.course_code == "CSCI0150"
        assert course.department == "CSCI"
    
    def test_course_to_dict(self):
        """Test converting course to dictionary."""
        course = Course(
            course_code="CSCI0150",
            title="Intro to CS",
            department="CSCI",
            instructor="John Doe",
            source=DataSource.CAB
        )
        data = course.to_dict()
        
        assert data["course_code"] == "CSCI0150"
        assert data["title"] == "Intro to CS"
        assert data["instructor"] == "John Doe"
        assert data["source"] == "CAB"
    
    def test_course_from_dict(self):
        """Test creating course from dictionary."""
        data = {
            "course_code": "CSCI0150",
            "title": "Intro to CS",
            "department": "CSCI",
            "source": "CAB"
        }
        course = Course.from_dict(data)
        
        assert course.course_code == "CSCI0150"
        assert course.source == DataSource.CAB
    
    def test_course_from_dict_with_unknown_source(self):
        """Test creating course with unknown source defaults correctly."""
        data = {
            "course_code": "TEST001",
            "title": "Test Course",
            "department": "TEST",
            "source": "InvalidSource"
        }
        course = Course.from_dict(data)
        assert course.source == DataSource.UNKNOWN
    
    def test_get_searchable_text(self):
        """Test generating searchable text from course."""
        course = Course(
            course_code="CSCI0150",
            title="Intro to Computer Science",
            department="CSCI",
            description="Learn programming basics.",
            instructor="Jane Smith"
        )
        text = course.get_searchable_text()
        
        assert "Intro to Computer Science" in text
        assert "Department: CSCI" in text
        assert "Learn programming basics" in text
        assert "Instructor: Jane Smith" in text
    
    def test_course_with_all_fields(self):
        """Test course with all optional fields."""
        course = Course(
            course_code="CSCI1420",
            title="Machine Learning",
            department="CSCI",
            description="Introduction to ML",
            instructor="Prof. AI",
            meeting_times="TTh 1:00-2:20",
            prerequisites="CSCI0200, MATH0520",
            source=DataSource.BOTH
        )
        
        assert course.meeting_times == "TTh 1:00-2:20"
        assert course.prerequisites == "CSCI0200, MATH0520"


class TestDataSource:
    """Tests for the DataSource enum."""
    
    def test_data_source_values(self):
        """Test that all expected data sources exist."""
        assert DataSource.CAB.value == "CAB"
        assert DataSource.BULLETIN.value == "Bulletin"
        assert DataSource.BOTH.value == "Both"
        assert DataSource.UNKNOWN.value == "Unknown"
    
    def test_data_source_from_string(self):
        """Test creating DataSource from string."""
        assert DataSource("CAB") == DataSource.CAB
        assert DataSource("Bulletin") == DataSource.BULLETIN


class TestCourseSearchResult:
    """Tests for CourseSearchResult model."""
    
    def test_search_result_creation(self):
        """Test creating a search result."""
        course = Course(
            course_code="CSCI0150",
            title="Intro to CS",
            department="CSCI"
        )
        result = CourseSearchResult(course=course, similarity=0.85)
        
        assert result.similarity == 0.85
        assert result.course.course_code == "CSCI0150"
    
    def test_search_result_to_dict(self):
        """Test converting search result to dict."""
        course = Course(
            course_code="CSCI0150",
            title="Intro to CS",
            department="CSCI"
        )
        result = CourseSearchResult(
            course=course,
            similarity=0.85,
            semantic_score=0.9,
            keyword_score=0.7
        )
        data = result.to_dict()
        
        assert data["similarity"] == 0.85
        assert data["semantic_score"] == 0.9
        assert data["keyword_score"] == 0.7
        assert data["course_code"] == "CSCI0150"


class TestQueryRequest:
    """Tests for QueryRequest model."""
    
    def test_query_request_defaults(self):
        """Test query request with default values."""
        request = QueryRequest(query="machine learning courses")
        
        assert request.query == "machine learning courses"
        assert request.department is None
        assert request.top_k == 5
    
    def test_query_request_with_filters(self):
        """Test query request with filters."""
        request = QueryRequest(
            query="intro courses",
            department="CSCI",
            source=DataSource.CAB,
            top_k=10
        )
        
        assert request.department == "CSCI"
        assert request.source == DataSource.CAB
        assert request.top_k == 10
    
    def test_query_request_top_k_bounds(self):
        """Test that top_k is bounded."""
        # Valid values
        QueryRequest(query="test", top_k=1)
        QueryRequest(query="test", top_k=20)
        
        # Invalid values should raise validation error
        with pytest.raises(ValueError):
            QueryRequest(query="test", top_k=0)
        
        with pytest.raises(ValueError):
            QueryRequest(query="test", top_k=21)
