"""Tests for storage backends."""

import json
import pytest
import tempfile
from pathlib import Path

from backend.etl.storage import FileStorage, get_storage
from backend.models import Course, DataSource


@pytest.fixture
def temp_storage():
    """Create a temporary file storage for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        file_path = Path(tmpdir) / "test_courses.json"
        storage = FileStorage(file_path=file_path)
        yield storage


@pytest.fixture
def sample_courses():
    """Create sample courses for testing."""
    return [
        Course(
            course_code="CSCI0150",
            title="Intro to CS",
            department="CSCI",
            description="Learn programming",
            source=DataSource.CAB
        ),
        Course(
            course_code="MATH0100",
            title="Calculus I",
            department="MATH",
            description="Differential calculus",
            source=DataSource.BULLETIN
        ),
        Course(
            course_code="PHIL0990",
            title="Metaphysics",
            department="PHIL",
            instructor="Dr. Philosopher",
            source=DataSource.BOTH
        )
    ]


class TestFileStorage:
    """Tests for FileStorage."""
    
    @pytest.mark.asyncio
    async def test_save_and_load_courses(self, temp_storage, sample_courses):
        """Test saving and loading courses."""
        # Save
        result = await temp_storage.save_courses(sample_courses)
        assert result is True
        assert temp_storage.exists()
        
        # Load
        loaded = await temp_storage.load_courses()
        assert len(loaded) == 3
        assert loaded[0].course_code == "CSCI0150"
        assert loaded[1].department == "MATH"
        assert loaded[2].instructor == "Dr. Philosopher"
    
    @pytest.mark.asyncio
    async def test_load_empty_storage(self, temp_storage):
        """Test loading from non-existent file returns empty list."""
        courses = await temp_storage.load_courses()
        assert courses == []
    
    @pytest.mark.asyncio
    async def test_clear_storage(self, temp_storage, sample_courses):
        """Test clearing storage."""
        # Save first
        await temp_storage.save_courses(sample_courses)
        assert temp_storage.exists()
        
        # Clear
        result = await temp_storage.clear()
        assert result is True
        assert not temp_storage.exists()
    
    @pytest.mark.asyncio
    async def test_clear_nonexistent_storage(self, temp_storage):
        """Test clearing non-existent storage doesn't error."""
        result = await temp_storage.clear()
        assert result is True
    
    @pytest.mark.asyncio
    async def test_save_preserves_all_fields(self, temp_storage):
        """Test that all course fields are preserved through save/load."""
        course = Course(
            course_code="TEST001",
            title="Test Course",
            department="TEST",
            description="A test course",
            instructor="Test Instructor",
            meeting_times="MWF 10:00",
            prerequisites="TEST000",
            source=DataSource.CAB
        )
        
        await temp_storage.save_courses([course])
        loaded = await temp_storage.load_courses()
        
        assert len(loaded) == 1
        loaded_course = loaded[0]
        assert loaded_course.course_code == "TEST001"
        assert loaded_course.title == "Test Course"
        assert loaded_course.description == "A test course"
        assert loaded_course.instructor == "Test Instructor"
        assert loaded_course.meeting_times == "MWF 10:00"
        assert loaded_course.prerequisites == "TEST000"
        assert loaded_course.source == DataSource.CAB
    
    @pytest.mark.asyncio
    async def test_save_creates_directory(self):
        """Test that save creates parent directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            nested_path = Path(tmpdir) / "nested" / "dirs" / "courses.json"
            storage = FileStorage(file_path=nested_path)
            
            course = Course(
                course_code="TEST001",
                title="Test",
                department="TEST"
            )
            
            result = await storage.save_courses([course])
            assert result is True
            assert nested_path.exists()
    
    def test_get_stats_nonexistent(self, temp_storage):
        """Test stats for non-existent storage."""
        stats = temp_storage.get_stats()
        assert stats["exists"] is False
        assert stats["size_bytes"] == 0
    
    @pytest.mark.asyncio
    async def test_get_stats_with_data(self, temp_storage, sample_courses):
        """Test stats for storage with data."""
        await temp_storage.save_courses(sample_courses)
        stats = temp_storage.get_stats()
        
        assert stats["exists"] is True
        assert stats["size_bytes"] > 0
        assert "modified_time" in stats
        assert "path" in stats


class TestGetStorage:
    """Tests for storage factory function."""
    
    def test_get_file_storage(self):
        """Test getting file storage."""
        storage = get_storage("file")
        assert isinstance(storage, FileStorage)
    
    def test_get_file_storage_with_path(self):
        """Test getting file storage with custom path."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "custom.json"
            storage = get_storage("file", file_path=path)
            assert storage.file_path == path
    
    def test_get_unknown_storage_raises(self):
        """Test that unknown storage type raises error."""
        with pytest.raises(ValueError, match="Unknown storage type"):
            get_storage("postgres")
