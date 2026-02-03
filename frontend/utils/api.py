"""
API client utilities for communicating with the backend.

Handles all HTTP requests to the FastAPI backend with
proper error handling and response parsing.
"""

import os
from dataclasses import dataclass
from typing import Optional

import requests

# API configuration
# In production (Fly.io), backend runs on same machine
# Use localhost since both services run in same container
API_URL = os.getenv("API_URL", "http://localhost:8000")
DEFAULT_TIMEOUT = 60  # Increased for production


@dataclass
class APIResponse:
    """Wrapper for API responses."""
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None


class CourseAPIClient:
    """
    Client for the Course Explorer API.
    
    Follows Single Responsibility Principle - only handles API communication.
    """
    
    def __init__(self, base_url: str = API_URL, timeout: int = DEFAULT_TIMEOUT):
        """
        Initialize the API client.
        
        Args:
            base_url: Base URL of the API server
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
    
    def health_check(self) -> bool:
        """Check if the API is running."""
        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=5
            )
            return response.status_code == 200
        except Exception:
            return False
    
    def get_departments(self) -> list[str]:
        """Fetch list of departments."""
        try:
            response = requests.get(
                f"{self.base_url}/departments",
                timeout=self.timeout
            )
            if response.status_code == 200:
                return response.json().get("departments", [])
        except Exception:
            pass
        return []
    
    def get_stats(self) -> Optional[dict]:
        """Fetch index statistics."""
        try:
            response = requests.get(
                f"{self.base_url}/stats",
                timeout=self.timeout
            )
            if response.status_code == 200:
                return response.json()
        except Exception:
            pass
        return None
    
    def search_courses(
        self,
        query: str,
        department: Optional[str] = None,
        source: Optional[str] = None,
        top_k: int = 5
    ) -> APIResponse:
        """
        Search for courses.
        
        Args:
            query: Search query text
            department: Optional department filter
            source: Optional source filter (CAB, Bulletin, All)
            top_k: Number of results
        
        Returns:
            APIResponse with search results or error
        """
        payload = {
            "q": query,
            "department": department if department and department != "All" else None,
            "source": source if source and source != "All" else None,
            "top_k": top_k
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/query",
                json=payload,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                return APIResponse(success=True, data=response.json())
            else:
                return APIResponse(
                    success=False,
                    error=f"API Error: {response.status_code} - {response.text}"
                )
                
        except requests.exceptions.Timeout:
            return APIResponse(
                success=False,
                error="Request timed out. The server might be processing a complex query."
            )
        except requests.exceptions.ConnectionError:
            return APIResponse(
                success=False,
                error="Could not connect to API server. Is it running?"
            )
        except Exception as e:
            return APIResponse(
                success=False,
                error=f"Error: {str(e)}"
            )
    
    def get_llm_status(self) -> Optional[dict]:
        """Get LLM backend status."""
        try:
            response = requests.get(
                f"{self.base_url}/llm-status",
                timeout=self.timeout
            )
            if response.status_code == 200:
                return response.json()
        except Exception:
            pass
        return None


# Singleton client instance
_client: Optional[CourseAPIClient] = None


def get_api_client() -> CourseAPIClient:
    """Get or create the singleton API client."""
    global _client
    if _client is None:
        _client = CourseAPIClient()
    return _client
