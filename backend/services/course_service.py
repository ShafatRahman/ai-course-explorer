"""
Course Service - handles course data operations.

Single Responsibility: Managing course data (CRUD operations, validation).
"""

import logging
from typing import Optional

from ..models import Course, DataSource

logger = logging.getLogger(__name__)


class CourseService:
    """
    Service for course data operations.
    
    Responsibilities (SRP):
    - Course data validation
    - Course normalization
    - Course lookup operations
    
    Does NOT handle:
    - Storage (delegated to Storage interface)
    - Search (delegated to SearchService)
    """
    
    def __init__(self, courses: Optional[list[dict]] = None):
        """
        Initialize the course service.
        
        Args:
            courses: Optional list of course dictionaries
        """
        self._courses: dict[str, dict] = {}
        self._departments: set[str] = set()
        
        if courses:
            self.load_courses(courses)
    
    def load_courses(self, courses: list[dict]) -> int:
        """
        Load courses into the service.
        
        Args:
            courses: List of course dictionaries
        
        Returns:
            Number of courses loaded
        """
        self._courses.clear()
        self._departments.clear()
        
        for course in courses:
            normalized = self._normalize_course(course)
            if normalized:
                code = normalized["course_code"]
                self._courses[code] = normalized
                if normalized.get("department"):
                    self._departments.add(normalized["department"])
        
        logger.info(f"Loaded {len(self._courses)} courses")
        return len(self._courses)
    
    def _normalize_course(self, course: dict) -> Optional[dict]:
        """
        Normalize a course dictionary.
        
        Args:
            course: Raw course dictionary
        
        Returns:
            Normalized course dictionary or None if invalid
        """
        code = course.get("course_code", "").upper().replace(" ", "")
        if not code:
            return None
        
        return {
            "course_code": code,
            "title": course.get("title", ""),
            "department": course.get("department", code[:4]).upper(),
            "description": course.get("description", ""),
            "instructor": course.get("instructor"),
            "meeting_times": course.get("meeting_times"),
            "prerequisites": course.get("prerequisites"),
            "source": course.get("source", "Unknown"),
        }
    
    def get_course(self, course_code: str) -> Optional[dict]:
        """
        Get a course by code.
        
        Args:
            course_code: Course code (case-insensitive)
        
        Returns:
            Course dictionary or None
        """
        normalized_code = course_code.upper().replace(" ", "")
        return self._courses.get(normalized_code)
    
    def get_all_courses(self) -> list[dict]:
        """Get all courses as a list."""
        return list(self._courses.values())
    
    def get_departments(self) -> list[str]:
        """Get sorted list of all departments."""
        return sorted(self._departments)
    
    def get_courses_by_department(self, department: str) -> list[dict]:
        """
        Get all courses in a department.
        
        Args:
            department: Department code
        
        Returns:
            List of courses in the department
        """
        dept_upper = department.upper()
        return [
            c for c in self._courses.values()
            if c.get("department") == dept_upper
        ]
    
    def get_courses_by_source(self, source: str) -> list[dict]:
        """
        Get all courses from a specific source.
        
        Args:
            source: Source name (CAB, Bulletin, Both)
        
        Returns:
            List of courses from the source
        """
        source_lower = source.lower()
        return [
            c for c in self._courses.values()
            if c.get("source", "").lower() == source_lower
            or c.get("source", "").lower() == "both"
        ]
    
    def get_stats(self) -> dict:
        """Get statistics about loaded courses."""
        sources: dict[str, int] = {}
        for course in self._courses.values():
            source = course.get("source", "Unknown")
            sources[source] = sources.get(source, 0) + 1
        
        return {
            "total_courses": len(self._courses),
            "departments": len(self._departments),
            "sources": sources,
        }
    
    def search_by_text(self, text: str, field: str = "title") -> list[dict]:
        """
        Simple text search on a field.
        
        Args:
            text: Text to search for
            field: Field to search in
        
        Returns:
            List of matching courses
        """
        text_lower = text.lower()
        return [
            c for c in self._courses.values()
            if text_lower in c.get(field, "").lower()
        ]
    
    @property
    def count(self) -> int:
        """Number of courses loaded."""
        return len(self._courses)
