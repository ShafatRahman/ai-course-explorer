"""
Storage implementations for course data.

This module provides concrete storage backends implementing BaseStorage.
The default FileStorage uses JSON files, suitable for development and
small-scale deployments.

For production, consider implementing:
- DatabaseStorage (PostgreSQL, MongoDB)
- CloudStorage (S3, GCS)
"""

import json
import logging
from pathlib import Path
from typing import Optional

from .base import BaseStorage
from ..models import Course
from ..config import COURSES_FILE

logger = logging.getLogger(__name__)


class FileStorage(BaseStorage):
    """
    File-based storage using JSON.
    
    Stores courses as a JSON array in a local file. Suitable for:
    - Development and testing
    - Small datasets (< 100k courses)
    - Single-server deployments
    
    For larger scale, consider DatabaseStorage or CloudStorage.
    
    Attributes:
        file_path: Path to the JSON file
    """
    
    def __init__(self, file_path: Optional[Path] = None):
        """
        Initialize file storage.
        
        Args:
            file_path: Path to JSON file (defaults to config.COURSES_FILE)
        """
        self.file_path = file_path or COURSES_FILE
        self.file_path = Path(self.file_path)
    
    async def save_courses(self, courses: list[Course]) -> bool:
        """
        Save courses to JSON file.
        
        Args:
            courses: List of Course objects
        
        Returns:
            True if successful
        """
        try:
            # Ensure directory exists
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Convert to dicts
            data = [c.to_dict() if isinstance(c, Course) else c for c in courses]
            
            # Write atomically (write to temp, then rename)
            temp_path = self.file_path.with_suffix('.tmp')
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            temp_path.rename(self.file_path)
            logger.info(f"Saved {len(courses)} courses to {self.file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving courses: {e}")
            return False
    
    async def load_courses(self) -> list[Course]:
        """
        Load courses from JSON file.
        
        Returns:
            List of Course objects
        """
        if not self.file_path.exists():
            logger.warning(f"Course file not found: {self.file_path}")
            return []
        
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            courses = [Course.from_dict(d) for d in data]
            logger.info(f"Loaded {len(courses)} courses from {self.file_path}")
            return courses
            
        except Exception as e:
            logger.error(f"Error loading courses: {e}")
            return []
    
    async def clear(self) -> bool:
        """
        Delete the course file.
        
        Returns:
            True if successful
        """
        try:
            if self.file_path.exists():
                self.file_path.unlink()
                logger.info(f"Deleted {self.file_path}")
            return True
        except Exception as e:
            logger.error(f"Error clearing storage: {e}")
            return False
    
    def exists(self) -> bool:
        """Check if the storage file exists."""
        return self.file_path.exists()
    
    def get_stats(self) -> dict:
        """Get storage statistics."""
        if not self.file_path.exists():
            return {"exists": False, "size_bytes": 0, "course_count": 0}
        
        stat = self.file_path.stat()
        return {
            "exists": True,
            "size_bytes": stat.st_size,
            "modified_time": stat.st_mtime,
            "path": str(self.file_path)
        }


# ============================================================================
# EXAMPLE: Database Storage (not implemented - for reference)
# ============================================================================
#
# class DatabaseStorage(BaseStorage):
#     """
#     Database-backed storage using SQLAlchemy.
#     
#     Suitable for:
#     - Production deployments
#     - Large datasets
#     - Multi-server setups
#     - Complex queries
#     """
#     
#     def __init__(self, connection_string: str):
#         self.engine = create_engine(connection_string)
#         self.Session = sessionmaker(bind=self.engine)
#     
#     async def save_courses(self, courses: list[Course]) -> bool:
#         session = self.Session()
#         try:
#             for course in courses:
#                 db_course = CourseModel(**course.to_dict())
#                 session.merge(db_course)  # Upsert
#             session.commit()
#             return True
#         except Exception as e:
#             session.rollback()
#             logger.error(f"Database error: {e}")
#             return False
#         finally:
#             session.close()
#     
#     async def load_courses(self) -> list[Course]:
#         session = self.Session()
#         try:
#             rows = session.query(CourseModel).all()
#             return [Course.from_dict(row.to_dict()) for row in rows]
#         finally:
#             session.close()
#     
#     async def clear(self) -> bool:
#         session = self.Session()
#         try:
#             session.query(CourseModel).delete()
#             session.commit()
#             return True
#         finally:
#             session.close()
#
# ============================================================================


def get_storage(storage_type: str = "file", **kwargs) -> BaseStorage:
    """
    Factory function to get a storage backend.
    
    Args:
        storage_type: Type of storage ("file", "database", etc.)
        **kwargs: Additional arguments for the storage backend
    
    Returns:
        Storage backend instance
    
    Example:
        storage = get_storage("file", file_path="/data/courses.json")
        storage = get_storage("database", connection_string="postgresql://...")
    """
    if storage_type == "file":
        return FileStorage(**kwargs)
    else:
        raise ValueError(f"Unknown storage type: {storage_type}")
