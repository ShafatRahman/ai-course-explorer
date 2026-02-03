"""
Root-level app module for convenient uvicorn startup.

This allows running the server with:
    uvicorn app:app --reload

Instead of:
    uvicorn backend.app:app --reload
"""

# Re-export the FastAPI app from backend
from backend.app import app

__all__ = ["app"]
