# Services package
"""
Service layer implementing business logic.

Services coordinate between different components (storage, retrieval, generation)
following the Single Responsibility Principle.
"""

from .course_service import CourseService
from .search_service import SearchService
from .container import ServiceContainer, get_container

__all__ = [
    "CourseService",
    "SearchService",
    "ServiceContainer",
    "get_container",
]
