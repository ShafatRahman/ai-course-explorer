"""
ETL Pipeline for merging and normalizing course data from multiple sources.

This pipeline:
1. Runs both scrapers (CAB and Bulletin)
2. Normalizes course codes and data
3. Merges records by course_code
4. Deduplicates and saves to JSON

CHANGE DETECTION (for production systems):
------------------------------------------
For systems requiring automatic data freshness, see change_detector.py.
Instead of always scraping both sources, you can check for changes first:

    from .change_detector import ChangeDetector
    
    detector = ChangeDetector()
    changes = detector.check_for_changes()
    
    if changes["changed"]:
        # Only scrape sources that actually changed
        courses = await pipeline.run(
            scrape_cab=changes["cab_changed"],
            scrape_bulletin=changes["bulletin_changed"]
        )
        detector.save_hashes(changes["current_hashes"])
    else:
        print(f"No changes since {changes['last_check']}")

Or use the high-level function:

    from .change_detector import check_and_update_if_changed
    result = await check_and_update_if_changed()  # Does everything automatically

This is useful for:
- Scheduled cron jobs that run frequently
- CI/CD pipelines that need to detect stale data
- Production systems with strict data freshness requirements
"""

import asyncio
import json
import logging
import re
from pathlib import Path
from typing import Optional

from .scraper_cab import CABScraper
from .scraper_bulletin import BulletinScraper

logger = logging.getLogger(__name__)


class ETLPipeline:
    """ETL pipeline for course data."""

    def __init__(self, output_path: Optional[Path] = None):
        """
        Initialize the ETL pipeline.

        Args:
            output_path: Path to save the merged course data
        """
        self.output_path = output_path or Path(__file__).parent.parent.parent / "data" / "courses.json"
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

    async def run(
        self,
        scrape_cab: bool = True,
        scrape_bulletin: bool = True,
        max_cab_departments: Optional[int] = None,
        max_bulletin_concentrations: Optional[int] = None
    ) -> list[dict]:
        """
        Run the full ETL pipeline.

        Args:
            scrape_cab: Whether to scrape CAB
            scrape_bulletin: Whether to scrape Bulletin
            max_cab_departments: Limit CAB departments (for testing)
            max_bulletin_concentrations: Limit Bulletin concentrations (for testing)

        Returns:
            List of merged course dictionaries
        """
        logger.info("Starting ETL pipeline...")

        all_courses = []

        # Scrape CAB
        if scrape_cab:
            try:
                cab_scraper = CABScraper(headless=True)
                cab_courses = await cab_scraper.scrape(max_departments=max_cab_departments)
                logger.info(f"CAB: Scraped {len(cab_courses)} courses")
                all_courses.extend(cab_courses)
            except Exception as e:
                logger.error(f"CAB scraping failed: {e}")

        # Scrape Bulletin
        if scrape_bulletin:
            try:
                bulletin_scraper = BulletinScraper()
                bulletin_courses = bulletin_scraper.scrape(max_concentrations=max_bulletin_concentrations)
                logger.info(f"Bulletin: Scraped {len(bulletin_courses)} courses")
                all_courses.extend(bulletin_courses)
            except Exception as e:
                logger.error(f"Bulletin scraping failed: {e}")

        # Normalize and merge
        merged_courses = self._merge_courses(all_courses)
        logger.info(f"Merged to {len(merged_courses)} unique courses")

        # Save to file
        self._save_courses(merged_courses)

        return merged_courses

    def _normalize_course_code(self, code: str) -> str:
        """Normalize a course code to standard format."""
        # Remove all whitespace
        code = re.sub(r'\s+', '', code)
        # Uppercase
        code = code.upper()
        return code

    def _merge_courses(self, courses: list[dict]) -> list[dict]:
        """
        Merge courses from multiple sources.

        Strategy:
        - Group by normalized course_code
        - Prefer CAB data for instructor and meeting_times
        - Prefer Bulletin data for description and prerequisites
        - Combine unique information
        """
        course_map: dict[str, dict] = {}

        for course in courses:
            code = self._normalize_course_code(course.get('course_code', ''))
            if not code:
                continue

            if code not in course_map:
                course_map[code] = {
                    "course_code": code,
                    "title": course.get('title', ''),
                    "instructor": course.get('instructor'),
                    "meeting_times": course.get('meeting_times'),
                    "prerequisites": course.get('prerequisites'),
                    "department": course.get('department', code[:4]),
                    "description": course.get('description', ''),
                    "source": course.get('source', 'Unknown'),
                    "sources": [course.get('source', 'Unknown')]
                }
            else:
                existing = course_map[code]
                source = course.get('source', 'Unknown')

                # Add to sources list
                if source not in existing.get('sources', []):
                    existing.setdefault('sources', []).append(source)

                # Merge fields with preference rules
                # Title: prefer longer/more descriptive
                if course.get('title') and (
                    not existing['title'] or 
                    len(course['title']) > len(existing['title'])
                ):
                    existing['title'] = course['title']

                # Instructor: prefer CAB (has current instructor info)
                if source == 'CAB' and course.get('instructor'):
                    existing['instructor'] = course['instructor']
                elif not existing['instructor'] and course.get('instructor'):
                    existing['instructor'] = course['instructor']

                # Meeting times: prefer CAB
                if source == 'CAB' and course.get('meeting_times'):
                    existing['meeting_times'] = course['meeting_times']
                elif not existing['meeting_times'] and course.get('meeting_times'):
                    existing['meeting_times'] = course['meeting_times']

                # Prerequisites: prefer Bulletin (has catalog info)
                if source == 'Bulletin' and course.get('prerequisites'):
                    existing['prerequisites'] = course['prerequisites']
                elif not existing['prerequisites'] and course.get('prerequisites'):
                    existing['prerequisites'] = course['prerequisites']

                # Description: prefer longer description
                if course.get('description') and (
                    not existing['description'] or 
                    len(course['description']) > len(existing['description'])
                ):
                    existing['description'] = course['description']

                # Update source to indicate both if applicable
                if len(existing.get('sources', [])) > 1:
                    existing['source'] = 'Both'

        # Convert to list and sort by course code
        merged = list(course_map.values())
        merged.sort(key=lambda x: x['course_code'])

        # Clean up the sources field for final output
        for course in merged:
            sources = course.pop('sources', [])
            if len(sources) > 1:
                course['source'] = 'Both'

        return merged

    def _save_courses(self, courses: list[dict]):
        """Save courses to JSON file."""
        with open(self.output_path, 'w', encoding='utf-8') as f:
            json.dump(courses, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved {len(courses)} courses to {self.output_path}")

    def load_courses(self) -> list[dict]:
        """Load courses from the JSON file."""
        if not self.output_path.exists():
            logger.warning(f"Course file not found: {self.output_path}")
            return []

        with open(self.output_path, 'r', encoding='utf-8') as f:
            return json.load(f)


async def main():
    """Test the ETL pipeline."""
    logging.basicConfig(level=logging.INFO)
    pipeline = ETLPipeline()

    # Run with limits for testing
    courses = await pipeline.run(
        max_cab_departments=2,
        max_bulletin_concentrations=3
    )

    print(f"\nTotal courses: {len(courses)}")
    print("\nSample courses:")
    for course in courses[:5]:
        print(f"  {course['course_code']}: {course['title']} ({course['source']})")


if __name__ == "__main__":
    asyncio.run(main())
