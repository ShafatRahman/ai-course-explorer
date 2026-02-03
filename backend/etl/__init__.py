# ETL package

# Abstract base classes (for extending with new sources)
from .base import BaseScraper, BaseStorage, BaseEmbedder, BaseVectorStore, BaseLLM

# Storage (always available)
from .storage import FileStorage, get_storage

# Pipeline (always available)
from .pipeline import ETLPipeline

# Change detection (always available)
from .change_detector import ChangeDetector, check_and_update_if_changed

# Scrapers - optional, require playwright which may not be installed in production
try:
    from .scraper_cab import CABScraper
except ImportError:
    CABScraper = None  # type: ignore

try:
    from .scraper_bulletin import BulletinScraper
except ImportError:
    BulletinScraper = None  # type: ignore

__all__ = [
    # Base classes
    "BaseScraper",
    "BaseStorage",
    "BaseEmbedder",
    "BaseVectorStore",
    "BaseLLM",
    # Scrapers (may be None if playwright not installed)
    "CABScraper",
    "BulletinScraper",
    # Pipeline
    "ETLPipeline",
    # Storage
    "FileStorage",
    "get_storage",
    # Change detection
    "ChangeDetector",
    "check_and_update_if_changed",
]
