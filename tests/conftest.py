"""
Pytest configuration and shared fixtures.

This file is automatically loaded by pytest and provides:
- Common fixtures for all tests
- Test configuration
- Setup/teardown hooks
"""

import sys
from pathlib import Path

import pytest

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


# ============================================================================
# Pytest Configuration
# ============================================================================

def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )


# ============================================================================
# Shared Fixtures
# ============================================================================

@pytest.fixture
def sample_course_dict():
    """Single sample course as a dictionary."""
    return {
        "course_code": "CSCI0150",
        "title": "Introduction to Computer Science",
        "department": "CSCI",
        "description": "Learn programming fundamentals using Java",
        "instructor": "John Smith",
        "meeting_times": "MWF 10:00-10:50am",
        "prerequisites": None,
        "source": "CAB"
    }


@pytest.fixture
def sample_courses_list():
    """List of sample courses as dictionaries."""
    return [
        {
            "course_code": "CSCI0150",
            "title": "Intro to Object-Oriented Programming",
            "department": "CSCI",
            "description": "Learn Java programming basics",
            "instructor": "John Smith",
            "source": "CAB"
        },
        {
            "course_code": "CSCI1420",
            "title": "Machine Learning",
            "department": "CSCI",
            "description": "ML algorithms and neural networks",
            "instructor": "Jane AI",
            "source": "CAB"
        },
        {
            "course_code": "MATH0100",
            "title": "Calculus I",
            "department": "MATH",
            "description": "Differential calculus",
            "source": "Bulletin"
        },
        {
            "course_code": "PHIL0990",
            "title": "Metaphysics",
            "department": "PHIL",
            "description": "Questions about reality",
            "source": "Both"
        }
    ]


@pytest.fixture
def temp_data_dir(tmp_path):
    """Create a temporary data directory."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    return data_dir
