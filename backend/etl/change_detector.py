"""
Change Detection Module for Course Data Sources.

===============================================================================
PLANNED FEATURE - NOT CURRENTLY INTEGRATED INTO MAIN ETL PIPELINE
===============================================================================

This module provides checksum-based change detection for the course data sources.
It is designed for systems that require more frequent data synchronization than
the current manual ETL approach.

HOW IT WORKS:
-------------
1. Fetches sample pages from CAB and Bulletin websites
2. Extracts meaningful content (removing dynamic elements like timestamps)
3. Computes SHA-256 hash of the content
4. Compares against previously stored hashes
5. If hashes differ, triggers a selective ETL run (only changed sources)
6. Stores new hashes for future comparisons

WHEN TO USE THIS:
-----------------
- Production systems requiring daily/hourly data freshness
- Systems where course data changes frequently (e.g., during registration periods)
- Automated CI/CD pipelines that need to detect stale data

CURRENT APPROACH (Manual ETL):
------------------------------
For this demo/assignment, we use manual ETL runs because:
- Course data is relatively stable within a semester
- Manual control is simpler for evaluation
- No need for background job infrastructure

TO INTEGRATE THIS INTO MAIN PIPELINE:
-------------------------------------
Replace the direct scraper calls in pipeline.py with:

    # Old approach (always scrape everything):
    # cab_courses = await cab_scraper.scrape()
    # bulletin_courses = bulletin_scraper.scrape()
    
    # New approach (check first, scrape only if changed):
    # detector = ChangeDetector()
    # changes = detector.check_for_changes()
    # if changes["cab_changed"]:
    #     cab_courses = await cab_scraper.scrape()
    # if changes["bulletin_changed"]:
    #     bulletin_courses = bulletin_scraper.scrape()
    # detector.save_hashes(changes["current_hashes"])

SCHEDULED JOB EXAMPLE (crontab):
--------------------------------
    # Check for updates daily at 3 AM
    0 3 * * * cd /path/to/project && python -c "
        import asyncio
        from backend.etl.change_detector import check_and_update_if_changed
        asyncio.run(check_and_update_if_changed())
    "

===============================================================================
"""

import hashlib
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# Store hashes alongside other data files
HASH_FILE = Path(__file__).parent.parent.parent / "data" / "source_hashes.json"


class ChangeDetector:
    """
    Detects changes in source websites using content hashing.
    
    This class provides a lightweight way to check if CAB or Bulletin
    have updated their course data without doing a full scrape.
    
    Attributes:
        cab_url: URL to check for CAB changes
        bulletin_url: URL to check for Bulletin changes
        session: Requests session for HTTP calls
    
    Example:
        detector = ChangeDetector()
        result = detector.check_for_changes()
        
        if result["changed"]:
            print(f"Changes detected: CAB={result['cab_changed']}, Bulletin={result['bulletin_changed']}")
            # Trigger ETL pipeline here
        else:
            print(f"No changes since {result['last_check']}")
    """

    def __init__(self):
        """Initialize the change detector with source URLs."""
        self.cab_url = "https://cab.brown.edu/"
        self.bulletin_url = "https://bulletin.brown.edu/the-college/concentrations/"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })

    def _compute_content_hash(self, html: str) -> str:
        """
        Compute a hash of meaningful page content.
        
        Removes dynamic elements (scripts, styles, meta tags) that change
        on every request but don't indicate actual content changes.
        
        Args:
            html: Raw HTML content
            
        Returns:
            First 16 characters of SHA-256 hash
        """
        soup = BeautifulSoup(html, 'html.parser')
        
        # Remove elements that change frequently but aren't content
        for tag in soup.find_all(['script', 'style', 'meta', 'noscript']):
            tag.decompose()
        
        # Remove comments
        from bs4 import Comment
        for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
            comment.extract()
        
        # Get text content, normalized
        text = soup.get_text(separator=' ', strip=True)
        text = ' '.join(text.split())  # Normalize whitespace
        
        # Compute hash
        return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]

    def _fetch_and_hash(self, url: str) -> str:
        """
        Fetch a URL and return hash of its content.
        
        Args:
            url: URL to fetch
            
        Returns:
            Content hash, or empty string on error
        """
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            return self._compute_content_hash(response.text)
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return ""

    def _get_cab_fingerprint(self) -> str:
        """
        Get content fingerprint for CAB.
        
        NOTE: CAB is a Single Page Application (SPA). The initial HTML
        doesn't contain course data - it's loaded via JavaScript.
        
        For accurate change detection, this should ideally:
        1. Use Playwright to render the page and hash rendered content, OR
        2. Hit a known API endpoint that returns course metadata, OR
        3. Check HTTP headers like Last-Modified or ETag if available
        
        Current implementation hashes the initial HTML, which will detect
        major site updates but may miss course-only changes.
        
        Returns:
            Content hash for CAB
        """
        # TODO: For production, use Playwright to render SPA content
        # Example with Playwright:
        #   async with async_playwright() as p:
        #       browser = await p.chromium.launch()
        #       page = await browser.new_page()
        #       await page.goto(self.cab_url)
        #       await page.wait_for_selector('.course-result')
        #       content = await page.content()
        #       return self._compute_content_hash(content)
        
        return self._fetch_and_hash(self.cab_url)

    def _get_bulletin_fingerprint(self) -> str:
        """
        Get content fingerprint for Bulletin.
        
        Bulletin is server-rendered HTML, so a simple fetch works well.
        We hash the concentrations listing page which links to all courses.
        
        Returns:
            Content hash for Bulletin
        """
        return self._fetch_and_hash(self.bulletin_url)

    def get_current_hashes(self) -> dict:
        """
        Fetch current content hashes from both sources.
        
        Returns:
            Dict with 'cab', 'bulletin' hashes and 'timestamp'
        """
        logger.info("Fetching current content hashes...")
        return {
            "cab": self._get_cab_fingerprint(),
            "bulletin": self._get_bulletin_fingerprint(),
            "timestamp": datetime.utcnow().isoformat()
        }

    def load_stored_hashes(self) -> Optional[dict]:
        """
        Load previously stored hashes from disk.
        
        Returns:
            Dict with stored hashes, or None if no previous hashes exist
        """
        if not HASH_FILE.exists():
            return None
        
        try:
            with open(HASH_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"Error reading hash file: {e}")
            return None

    def save_hashes(self, hashes: dict):
        """
        Save current hashes to disk for future comparison.
        
        Args:
            hashes: Dict with 'cab', 'bulletin', and 'timestamp' keys
        """
        HASH_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(HASH_FILE, 'w') as f:
            json.dump(hashes, f, indent=2)
        logger.info(f"Saved hashes to {HASH_FILE}")

    def check_for_changes(self) -> dict:
        """
        Check if sources have changed since last check.
        
        This is the main entry point for change detection. It:
        1. Fetches current content hashes
        2. Compares against stored hashes
        3. Returns detailed change information
        
        Returns:
            Dict containing:
                - changed (bool): True if any source changed
                - cab_changed (bool): True if CAB changed
                - bulletin_changed (bool): True if Bulletin changed
                - reason (str): 'first_run', 'content_changed', or 'no_change'
                - last_check (str): ISO timestamp of previous check
                - current_hashes (dict): Current hash values
                - previous_hashes (dict): Previous hash values (if any)
        """
        current = self.get_current_hashes()
        stored = self.load_stored_hashes()

        # First run - no previous hashes to compare
        if stored is None:
            logger.info("No previous hashes found - treating as first run")
            return {
                "changed": True,
                "cab_changed": True,
                "bulletin_changed": True,
                "reason": "first_run",
                "last_check": None,
                "current_hashes": current,
                "previous_hashes": None
            }

        # Compare hashes
        cab_changed = current["cab"] != stored.get("cab", "")
        bulletin_changed = current["bulletin"] != stored.get("bulletin", "")
        any_changed = cab_changed or bulletin_changed

        if any_changed:
            logger.info(f"Changes detected - CAB: {cab_changed}, Bulletin: {bulletin_changed}")
        else:
            logger.info("No changes detected")

        return {
            "changed": any_changed,
            "cab_changed": cab_changed,
            "bulletin_changed": bulletin_changed,
            "reason": "content_changed" if any_changed else "no_change",
            "last_check": stored.get("timestamp"),
            "current_hashes": current,
            "previous_hashes": stored
        }


async def check_and_update_if_changed() -> dict:
    """
    High-level function to check for changes and run ETL if needed.
    
    This function encapsulates the full workflow:
    1. Check for changes using ChangeDetector
    2. If changes detected, run ETL pipeline (only for changed sources)
    3. Rebuild the search index
    4. Save new hashes
    
    Returns:
        Dict with 'status' ('updated', 'no_changes', or 'error') and details
    
    Example usage in a scheduled job:
        import asyncio
        from backend.etl.change_detector import check_and_update_if_changed
        
        result = asyncio.run(check_and_update_if_changed())
        print(f"Update result: {result}")
    """
    from .pipeline import ETLPipeline
    from ..rag import get_vector_store
    
    detector = ChangeDetector()
    
    try:
        result = detector.check_for_changes()
        
        if not result["changed"]:
            return {
                "status": "no_changes",
                "last_check": result["last_check"],
                "message": "No changes detected in source data"
            }
        
        logger.info(f"Changes detected, running ETL (CAB={result['cab_changed']}, Bulletin={result['bulletin_changed']})")
        
        # Run ETL only for changed sources
        pipeline = ETLPipeline()
        courses = await pipeline.run(
            scrape_cab=result["cab_changed"],
            scrape_bulletin=result["bulletin_changed"]
        )
        
        # Rebuild search index
        vector_store = get_vector_store()
        vector_store.build_index(courses)
        vector_store.save()
        
        # Save new hashes after successful update
        detector.save_hashes(result["current_hashes"])
        
        return {
            "status": "updated",
            "courses_count": len(courses),
            "cab_updated": result["cab_changed"],
            "bulletin_updated": result["bulletin_changed"],
            "timestamp": result["current_hashes"]["timestamp"]
        }
        
    except Exception as e:
        logger.error(f"Error during change detection/update: {e}")
        return {
            "status": "error",
            "error": str(e)
        }


# ============================================================================
# EXAMPLE: How to use this in a standalone script
# ============================================================================
#
# Create a file: scripts/check_updates.py
#
#     #!/usr/bin/env python3
#     """Check for course data updates and refresh if needed."""
#     
#     import asyncio
#     import logging
#     import sys
#     from pathlib import Path
#     
#     sys.path.insert(0, str(Path(__file__).parent.parent))
#     
#     from backend.etl.change_detector import check_and_update_if_changed
#     
#     logging.basicConfig(
#         level=logging.INFO,
#         format='%(asctime)s - %(levelname)s - %(message)s'
#     )
#     
#     if __name__ == "__main__":
#         result = asyncio.run(check_and_update_if_changed())
#         print(f"Result: {result}")
#         sys.exit(0 if result["status"] != "error" else 1)
#
# ============================================================================
