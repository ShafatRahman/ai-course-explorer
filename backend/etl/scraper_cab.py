"""
CAB (Courses @ Brown) Scraper using Playwright.

CAB is a JavaScript-rendered SPA that requires browser automation to scrape.
This scraper iterates through departments and extracts course information.
"""

import asyncio
import logging
import re
from typing import Optional
from playwright.async_api import async_playwright, Page, Browser

logger = logging.getLogger(__name__)


class CABScraper:
    """Scraper for Courses @ Brown (CAB) website."""

    def __init__(self, headless: bool = True, timeout: int = 30000):
        """
        Initialize the CAB scraper.

        Args:
            headless: Whether to run browser in headless mode
            timeout: Default timeout for page operations in milliseconds
        """
        self.headless = headless
        self.timeout = timeout
        self.base_url = "https://cab.brown.edu/"
        self.courses: list[dict] = []

    async def scrape(self, max_departments: Optional[int] = None) -> list[dict]:
        """
        Scrape course data from CAB.

        Args:
            max_departments: Limit number of departments to scrape (for testing)

        Returns:
            List of course dictionaries
        """
        logger.info("Starting CAB scraper...")
        self.courses = []

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            context = await browser.new_context()
            page = await context.new_page()
            page.set_default_timeout(self.timeout)

            try:
                await self._scrape_courses(page, max_departments)
            except Exception as e:
                logger.error(f"Error during CAB scraping: {e}")
                raise
            finally:
                await browser.close()

        logger.info(f"CAB scraper completed. Found {len(self.courses)} courses.")
        return self.courses

    async def _scrape_courses(self, page: Page, max_departments: Optional[int] = None):
        """Main scraping logic."""
        await page.goto(self.base_url)
        await page.wait_for_load_state("networkidle")

        # Get list of departments from the dropdown
        departments = await self._get_departments(page)
        logger.info(f"Found {len(departments)} departments")

        if max_departments:
            departments = departments[:max_departments]

        for i, dept in enumerate(departments):
            logger.info(f"Scraping department {i+1}/{len(departments)}: {dept['name']}")
            try:
                await self._scrape_department(page, dept)
            except Exception as e:
                logger.warning(f"Error scraping department {dept['name']}: {e}")
                continue

    async def _get_departments(self, page: Page) -> list[dict]:
        """Extract department list from the dropdown."""
        # Wait for the subject dropdown to be available (updated selector)
        await page.wait_for_selector('#crit-subject', timeout=10000)

        # Get all options from the Subject dropdown
        departments = await page.evaluate("""
            () => {
                const select = document.querySelector('#crit-subject');
                if (!select) return [];
                return Array.from(select.options)
                    .filter(opt => opt.value && opt.value.trim() !== '')
                    .map(opt => ({
                        value: opt.value,
                        name: opt.textContent.trim()
                    }));
            }
        """)
        return departments

    async def _scrape_department(self, page: Page, dept: dict):
        """Scrape all courses from a specific department."""
        # Navigate back to main page if needed
        if page.url != self.base_url:
            await page.goto(self.base_url)
            await page.wait_for_load_state("networkidle")

        # Select the department (updated selector)
        await page.select_option('#crit-subject', dept['value'])

        # Click Find Courses button (using specific ID to avoid ambiguity)
        await page.click('#search-button')

        # Wait for results to load
        await asyncio.sleep(2)  # Allow time for AJAX request
        await page.wait_for_load_state("networkidle")

        # Extract course cards
        courses = await self._extract_courses(page, dept['name'])
        self.courses.extend(courses)

    async def _extract_courses(self, page: Page, department_name: str) -> list[dict]:
        """Extract course information from the results page."""
        courses = []

        # Wait for course results to appear
        try:
            await page.wait_for_selector('.result', timeout=5000)
        except Exception:
            logger.debug(f"No courses found for department: {department_name}")
            return courses

        # Extract course data from the page (updated for current CAB structure)
        course_data = await page.evaluate("""
            () => {
                const courses = [];
                const courseElements = document.querySelectorAll('.result');

                courseElements.forEach(el => {
                    const codeEl = el.querySelector('.result__code');
                    const titleEl = el.querySelector('.result__title');
                    
                    // Instructor is in result__flex--9 (after "Instructor:" sr-only span)
                    const instrEl = el.querySelector('.result__flex--9');
                    // Meeting times is in flex--grow (after "Meets:" sr-only span)
                    const timeEl = el.querySelector('.flex--grow');

                    if (codeEl) {
                        courses.push({
                            code: codeEl ? codeEl.textContent.trim() : '',
                            title: titleEl ? titleEl.textContent.trim() : '',
                            instructor: instrEl ? instrEl.textContent.replace('Instructor:', '').trim() : null,
                            meeting_times: timeEl ? timeEl.textContent.replace('Meets:', '').trim() : null,
                            description: ''  // CAB doesn't show descriptions in search results
                        });
                    }
                });

                return courses;
            }
        """)

        # Process and normalize the extracted data
        for course in course_data:
            normalized = self._normalize_course(course, department_name)
            if normalized:
                courses.append(normalized)

        return courses

    def _normalize_course(self, raw_course: dict, department_name: str) -> Optional[dict]:
        """Normalize a raw course record to the unified schema."""
        # Extract department code from course code or department name
        course_code = raw_course.get('code', '').strip()
        title = raw_course.get('title', '').strip()

        # Try to extract course code from title if not found separately
        if not course_code and title:
            match = re.match(r'^([A-Z]{4}\s*\d{4}[A-Z]?)\s*[-:.]?\s*(.*)$', title)
            if match:
                course_code = match.group(1)
                title = match.group(2).strip() or title

        if not course_code:
            return None

        # Normalize course code (remove spaces)
        course_code = re.sub(r'\s+', '', course_code.upper())

        # Extract department from course code
        dept_match = re.match(r'^([A-Z]{4})', course_code)
        department = dept_match.group(1) if dept_match else department_name.split('(')[0].strip()

        return {
            "course_code": course_code,
            "title": title,
            "instructor": raw_course.get('instructor'),
            "meeting_times": raw_course.get('meeting_times'),
            "prerequisites": None,  # CAB doesn't typically show prerequisites
            "department": department,
            "description": raw_course.get('description', ''),
            "source": "CAB"
        }


async def main():
    """Test the CAB scraper."""
    logging.basicConfig(level=logging.INFO)
    scraper = CABScraper(headless=True)
    courses = await scraper.scrape(max_departments=2)  # Limit for testing
    print(f"Scraped {len(courses)} courses")
    for course in courses[:5]:
        print(course)


if __name__ == "__main__":
    asyncio.run(main())
