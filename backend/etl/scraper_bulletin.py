"""
Brown University Bulletin Scraper using BeautifulSoup.

The Bulletin contains course descriptions and requirements for concentrations.
This scraper extracts course information from concentration pages.
"""

import logging
import re
import time
from typing import Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class BulletinScraper:
    """Scraper for Brown University Bulletin website."""

    def __init__(self, delay: float = 0.5):
        """
        Initialize the Bulletin scraper.

        Args:
            delay: Delay between requests in seconds (to be polite)
        """
        self.delay = delay
        self.base_url = "https://bulletin.brown.edu"
        self.concentrations_url = f"{self.base_url}/the-college/concentrations/"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
        self.courses: list[dict] = []
        self.seen_codes: set[str] = set()

    def scrape(self, max_concentrations: Optional[int] = None) -> list[dict]:
        """
        Scrape course data from the Bulletin.

        Args:
            max_concentrations: Limit number of concentrations to scrape (for testing)

        Returns:
            List of course dictionaries
        """
        logger.info("Starting Bulletin scraper...")
        self.courses = []
        self.seen_codes = set()

        # Get list of concentrations
        concentrations = self._get_concentrations()
        logger.info(f"Found {len(concentrations)} concentrations")

        if max_concentrations:
            concentrations = concentrations[:max_concentrations]

        for i, conc in enumerate(concentrations):
            logger.info(f"Scraping concentration {i+1}/{len(concentrations)}: {conc['name']}")
            try:
                self._scrape_concentration(conc)
            except Exception as e:
                logger.warning(f"Error scraping concentration {conc['name']}: {e}")
                continue
            time.sleep(self.delay)

        logger.info(f"Bulletin scraper completed. Found {len(self.courses)} courses.")
        return self.courses

    def _get_concentrations(self) -> list[dict]:
        """Get list of all concentrations from the main page."""
        response = self.session.get(self.concentrations_url)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        concentrations = []
        # Find all concentration links
        for link in soup.select('a[href*="/the-college/concentrations/"]'):
            href = link.get('href', '')
            name = link.get_text(strip=True)
            if href and name and href != '/the-college/concentrations/':
                full_url = urljoin(self.base_url, href)
                if full_url != self.concentrations_url:
                    concentrations.append({
                        'name': name,
                        'url': full_url
                    })

        # Remove duplicates while preserving order
        seen = set()
        unique = []
        for conc in concentrations:
            if conc['url'] not in seen:
                seen.add(conc['url'])
                unique.append(conc)

        return unique

    def _scrape_concentration(self, concentration: dict):
        """Scrape courses from a concentration page."""
        response = self.session.get(concentration['url'])
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        # Find all course references (format: DEPT 0000 or DEPT0000)
        course_pattern = re.compile(r'([A-Z]{4})\s*(\d{4}[A-Z]?)')

        # Extract course codes from links
        for link in soup.select('a[href*="/search/?P="]'):
            href = link.get('href', '')
            match = re.search(r'P=([A-Z]{4})%20(\d{4}[A-Z]?)', href)
            if match:
                dept = match.group(1)
                num = match.group(2)
                course_code = f"{dept}{num}"

                if course_code not in self.seen_codes:
                    self.seen_codes.add(course_code)
                    # Get course details from the search page
                    course = self._get_course_details(course_code, dept, link.get_text(strip=True))
                    if course:
                        self.courses.append(course)

        # Also find course codes mentioned in text
        text_content = soup.get_text()
        for match in course_pattern.finditer(text_content):
            dept = match.group(1)
            num = match.group(2)
            course_code = f"{dept}{num}"

            if course_code not in self.seen_codes:
                self.seen_codes.add(course_code)
                course = self._get_course_details(course_code, dept)
                if course:
                    self.courses.append(course)

    def _get_course_details(self, course_code: str, department: str, 
                           title_hint: Optional[str] = None) -> Optional[dict]:
        """
        Get detailed course information from the Bulletin search.

        Args:
            course_code: Course code (e.g., "CSCI0150")
            department: Department code (e.g., "CSCI")
            title_hint: Optional title from the link text

        Returns:
            Course dictionary or None if not found
        """
        # Format the search URL
        formatted_code = f"{course_code[:4]}%20{course_code[4:]}"
        search_url = f"{self.base_url}/search/?P={formatted_code}"

        try:
            time.sleep(self.delay / 2)  # Smaller delay for detail requests
            response = self.session.get(search_url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            # Try to extract course information
            title = self._extract_title(soup, title_hint)
            description = self._extract_description(soup)
            prerequisites = self._extract_prerequisites(soup)

            return {
                "course_code": course_code,
                "title": title or f"{department} Course",
                "instructor": None,  # Bulletin doesn't typically show instructors
                "meeting_times": None,  # Bulletin doesn't show meeting times
                "prerequisites": prerequisites,
                "department": department,
                "description": description or "",
                "source": "Bulletin"
            }

        except Exception as e:
            logger.debug(f"Could not get details for {course_code}: {e}")
            # Return basic info even if details fail
            return {
                "course_code": course_code,
                "title": title_hint or f"{department} Course",
                "instructor": None,
                "meeting_times": None,
                "prerequisites": None,
                "department": department,
                "description": "",
                "source": "Bulletin"
            }

    def _extract_title(self, soup: BeautifulSoup, hint: Optional[str] = None) -> Optional[str]:
        """Extract course title from the page."""
        # Try to find title in search result h3 first (most reliable)
        # Format: "CSCI 0150.  Introduction to Object-Oriented Programming..."
        h3 = soup.select_one('article.searchresult h3, .search-courseresult h3')
        if h3:
            text = h3.get_text(strip=True)
            # Remove course code prefix (e.g., "CSCI 0150.  ")
            text = re.sub(r'^[A-Z]{4}\s*\d{4}[A-Z]?\.\s*', '', text)
            if text and len(text) > 3:
                return text

        # Try other selectors
        title_selectors = [
            '.courseblocktitle',
            '.course-title',
            'h1.page-title',
        ]

        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                # Clean up the title - remove course code if present
                text = re.sub(r'^[A-Z]{4}\s*\d{4}[A-Z]?\s*[-:.]\s*', '', text)
                # Skip generic titles like "Brown University" or "Search Results"
                if text and len(text) > 3 and text not in ('Brown University', 'Search Results'):
                    return text

        # Fall back to hint
        if hint:
            # Clean the hint
            hint = re.sub(r'^[A-Z]{4}\s*\d{4}[A-Z]?\s*[-:.]\s*', '', hint)
            if hint and len(hint) > 3:
                return hint

        return None

    def _extract_description(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract course description from the page."""
        desc_selectors = [
            '.courseblockdesc',
            '.course-description',
            '.description',
            'p'
        ]

        for selector in desc_selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text(strip=True)
                # Look for description-like content (longer text)
                if len(text) > 50:
                    return text[:1000]  # Limit description length

        return None

    def _extract_prerequisites(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract prerequisites from the page."""
        # Look for prerequisite mentions
        prereq_patterns = [
            r'[Pp]rerequisites?:\s*([^.]+)',
            r'[Rr]equired:\s*([^.]+)',
            r'[Pp]rior course[s]?:\s*([^.]+)'
        ]

        text = soup.get_text()
        for pattern in prereq_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()[:200]  # Limit length

        return None


def main():
    """Test the Bulletin scraper."""
    logging.basicConfig(level=logging.INFO)
    scraper = BulletinScraper()
    courses = scraper.scrape(max_concentrations=3)  # Limit for testing
    print(f"Scraped {len(courses)} courses")
    for course in courses[:5]:
        print(course)


if __name__ == "__main__":
    main()
