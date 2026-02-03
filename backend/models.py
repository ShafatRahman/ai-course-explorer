"""
Data models for the AI Course Explorer.

This module defines the core data structures used throughout the application.
Using Pydantic models provides:
- Type safety and validation
- Easy serialization/deserialization
- Self-documenting schemas
- Reusability across modules
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class DataSource(str, Enum):
    """Source of course data."""
    CAB = "CAB"
    BULLETIN = "Bulletin"
    BOTH = "Both"
    UNKNOWN = "Unknown"


class Course(BaseModel):
    """
    Represents a single course.
    
    This is the unified schema for course data from all sources.
    All scrapers should normalize their data to this format.
    """
    course_code: str = Field(..., description="Unique course code (e.g., 'CSCI0150')")
    title: str = Field(..., description="Course title")
    department: str = Field(..., description="Department code (e.g., 'CSCI')")
    description: str = Field(default="", description="Course description")
    instructor: Optional[str] = Field(default=None, description="Instructor name(s)")
    meeting_times: Optional[str] = Field(default=None, description="Meeting schedule")
    prerequisites: Optional[str] = Field(default=None, description="Prerequisite courses")
    source: DataSource = Field(default=DataSource.UNKNOWN, description="Data source")
    
    @field_validator('course_code')
    @classmethod
    def normalize_course_code(cls, v: str) -> str:
        """Normalize course code to uppercase without spaces."""
        return v.upper().replace(' ', '')
    
    @field_validator('department')
    @classmethod
    def normalize_department(cls, v: str) -> str:
        """Normalize department to uppercase."""
        return v.upper()
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "course_code": self.course_code,
            "title": self.title,
            "department": self.department,
            "description": self.description,
            "instructor": self.instructor,
            "meeting_times": self.meeting_times,
            "prerequisites": self.prerequisites,
            "source": self.source.value
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Course":
        """Create Course from dictionary."""
        # Handle source as string or enum
        source = data.get("source", "Unknown")
        if isinstance(source, str):
            try:
                source = DataSource(source)
            except ValueError:
                source = DataSource.UNKNOWN
        
        return cls(
            course_code=data.get("course_code", ""),
            title=data.get("title", ""),
            department=data.get("department", ""),
            description=data.get("description", ""),
            instructor=data.get("instructor"),
            meeting_times=data.get("meeting_times"),
            prerequisites=data.get("prerequisites"),
            source=source
        )
    
    def get_searchable_text(self) -> str:
        """Get combined text for embedding/search."""
        parts = [self.title, f"Department: {self.department}"]
        
        if self.description:
            parts.append(self.description)
        if self.instructor:
            parts.append(f"Instructor: {self.instructor}")
        if self.prerequisites:
            parts.append(f"Prerequisites: {self.prerequisites}")
        
        return " ".join(parts)


class CourseSearchResult(BaseModel):
    """A course with search-related metadata."""
    course: Course
    similarity: float = Field(..., ge=0, le=1, description="Similarity score 0-1")
    semantic_score: Optional[float] = Field(default=None, description="Semantic search score")
    keyword_score: Optional[float] = Field(default=None, description="Keyword search score")
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API response."""
        result = self.course.to_dict()
        result["similarity"] = self.similarity
        if self.semantic_score is not None:
            result["semantic_score"] = self.semantic_score
        if self.keyword_score is not None:
            result["keyword_score"] = self.keyword_score
        return result


class QueryRequest(BaseModel):
    """Request model for course search queries."""
    query: str = Field(..., min_length=1, description="Search query text")
    department: Optional[str] = Field(default=None, description="Filter by department")
    source: Optional[DataSource] = Field(default=None, description="Filter by data source")
    top_k: int = Field(default=5, ge=1, le=20, description="Number of results")


class QueryResponse(BaseModel):
    """Response model for course search queries."""
    query: str
    answer: str
    courses: list[dict]
    latency_ms: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class IndexStats(BaseModel):
    """Statistics about the vector index."""
    total_courses: int
    departments: int
    sources: dict[str, int]
    index_size: int
    last_updated: Optional[datetime] = None
