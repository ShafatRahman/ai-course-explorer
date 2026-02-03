"""
Time parsing utilities for structured filtering of course meeting times.

Parses meeting_times like "MWF 10:00-10:50am", "TTh 2:30-3:50pm", "F 3:00-5:30pm"
to enable queries like "courses on Fridays after 3pm".
"""

import re
import logging
from dataclasses import dataclass
from typing import Optional
from datetime import time

logger = logging.getLogger(__name__)


# Day mappings
DAY_PATTERNS = {
    'M': 'Monday',
    'T': 'Tuesday',  # Note: 'T' alone is Tuesday, 'Th' is Thursday
    'W': 'Wednesday',
    'Th': 'Thursday',
    'F': 'Friday',
    'Sa': 'Saturday',
    'Su': 'Sunday',
}

# Query keywords to days
QUERY_DAY_KEYWORDS = {
    'monday': ['M'],
    'mon': ['M'],
    'tuesday': ['T'],
    'tue': ['T'],
    'tues': ['T'],
    'wednesday': ['W'],
    'wed': ['W'],
    'thursday': ['Th'],
    'thu': ['Th'],
    'thur': ['Th'],
    'thurs': ['Th'],
    'friday': ['F'],
    'fri': ['F'],
    'saturday': ['Sa'],
    'sat': ['Sa'],
    'sunday': ['Su'],
    'sun': ['Su'],
    'weekday': ['M', 'T', 'W', 'Th', 'F'],
    'weekdays': ['M', 'T', 'W', 'Th', 'F'],
    'weekend': ['Sa', 'Su'],
    'weekends': ['Sa', 'Su'],
    'mwf': ['M', 'W', 'F'],
    'tth': ['T', 'Th'],
}


@dataclass
class ParsedMeetingTime:
    """Parsed meeting time with structured fields."""
    days: list[str]  # ['M', 'W', 'F'] etc.
    start_time: Optional[time]  # e.g., time(10, 0)
    end_time: Optional[time]  # e.g., time(10, 50)
    raw: str  # Original string
    
    def meets_on_day(self, day_code: str) -> bool:
        """Check if course meets on a specific day."""
        return day_code in self.days
    
    def meets_after(self, check_time: time) -> bool:
        """Check if course meets after a specific time."""
        if self.start_time is None:
            return False
        return self.start_time >= check_time
    
    def meets_before(self, check_time: time) -> bool:
        """Check if course meets before a specific time."""
        if self.start_time is None:
            return False
        return self.start_time <= check_time


@dataclass
class TimeFilter:
    """Filter criteria for time-based course filtering."""
    days: Optional[list[str]] = None  # Required days (any match)
    after_time: Optional[time] = None  # Start time must be >= this
    before_time: Optional[time] = None  # Start time must be <= this
    
    def matches(self, parsed: ParsedMeetingTime) -> bool:
        """Check if a parsed meeting time matches this filter."""
        # Check days (any matching day is OK)
        if self.days:
            if not any(parsed.meets_on_day(d) for d in self.days):
                return False
        
        # Check after time
        if self.after_time and not parsed.meets_after(self.after_time):
            return False
        
        # Check before time
        if self.before_time and not parsed.meets_before(self.before_time):
            return False
        
        return True


def parse_meeting_time(meeting_time_str: str) -> Optional[ParsedMeetingTime]:
    """
    Parse a meeting time string into structured format.
    
    Examples:
        "MWF 10:00-10:50am" -> days=['M','W','F'], start=10:00, end=10:50
        "TTh 2:30-3:50pm" -> days=['T','Th'], start=14:30, end=15:50
        "F 3:00-5:30pm" -> days=['F'], start=15:00, end=17:30
    """
    if not meeting_time_str:
        return None
    
    meeting_time_str = meeting_time_str.strip()
    
    # Extract days (letters at the start)
    days = []
    day_match = re.match(r'^([A-Za-z]+)\s*', meeting_time_str)
    if day_match:
        day_str = day_match.group(1)
        # Parse day codes - handle 'Th' specially
        i = 0
        while i < len(day_str):
            if i + 1 < len(day_str) and day_str[i:i+2] in ['Th', 'Sa', 'Su']:
                days.append(day_str[i:i+2])
                i += 2
            elif day_str[i] in DAY_PATTERNS:
                days.append(day_str[i])
                i += 1
            else:
                i += 1
    
    # Extract time range
    # Pattern: "10:00-10:50am" or "2:30-3:50pm" or "10:00am-10:50am"
    time_pattern = r'(\d{1,2}):?(\d{2})?\s*(am|pm)?\s*[-to]+\s*(\d{1,2}):?(\d{2})?\s*(am|pm)?'
    time_match = re.search(time_pattern, meeting_time_str, re.IGNORECASE)
    
    start_time = None
    end_time = None
    
    if time_match:
        start_hour = int(time_match.group(1))
        start_min = int(time_match.group(2) or 0)
        start_ampm = time_match.group(3)
        
        end_hour = int(time_match.group(4))
        end_min = int(time_match.group(5) or 0)
        end_ampm = time_match.group(6)
        
        # If only end has am/pm, apply to both
        if not start_ampm and end_ampm:
            start_ampm = end_ampm
        
        # Convert to 24-hour
        if start_ampm:
            start_hour = _convert_to_24h(start_hour, start_ampm)
        if end_ampm:
            end_hour = _convert_to_24h(end_hour, end_ampm)
        
        try:
            start_time = time(start_hour, start_min)
            end_time = time(end_hour, end_min)
        except ValueError:
            logger.debug(f"Invalid time in: {meeting_time_str}")
    
    if not days and start_time is None:
        return None
    
    return ParsedMeetingTime(
        days=days,
        start_time=start_time,
        end_time=end_time,
        raw=meeting_time_str
    )


def _convert_to_24h(hour: int, ampm: str) -> int:
    """Convert 12-hour to 24-hour format."""
    ampm = ampm.lower()
    if ampm == 'am':
        return 0 if hour == 12 else hour
    else:  # pm
        return hour if hour == 12 else hour + 12


def parse_time_query(query: str) -> Optional[TimeFilter]:
    """
    Extract time filter from a natural language query.
    
    Examples:
        "courses on Fridays" -> days=['F']
        "after 3pm" -> after_time=15:00
        "Friday afternoon" -> days=['F'], after_time=12:00
        "morning classes on MWF" -> days=['M','W','F'], before_time=12:00
    """
    query_lower = query.lower()
    
    filter_days = []
    after_time = None
    before_time = None
    
    # Extract days from query
    for keyword, day_codes in QUERY_DAY_KEYWORDS.items():
        if keyword in query_lower:
            filter_days.extend(day_codes)
    
    # Remove duplicates while preserving order
    filter_days = list(dict.fromkeys(filter_days))
    
    # Extract time constraints
    # Pattern: "after 3pm", "before 10am", "at 2:30pm"
    after_match = re.search(r'after\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?', query_lower)
    if after_match:
        hour = int(after_match.group(1))
        minute = int(after_match.group(2) or 0)
        ampm = after_match.group(3) or ('pm' if hour <= 6 else 'am')  # Default pm for small numbers
        hour = _convert_to_24h(hour, ampm)
        try:
            after_time = time(hour, minute)
        except ValueError:
            pass
    
    before_match = re.search(r'before\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?', query_lower)
    if before_match:
        hour = int(before_match.group(1))
        minute = int(before_match.group(2) or 0)
        ampm = before_match.group(3) or 'pm'
        hour = _convert_to_24h(hour, ampm)
        try:
            before_time = time(hour, minute)
        except ValueError:
            pass
    
    # Handle "morning", "afternoon", "evening"
    if 'morning' in query_lower:
        before_time = before_time or time(12, 0)
    if 'afternoon' in query_lower:
        after_time = after_time or time(12, 0)
        before_time = before_time or time(17, 0)
    if 'evening' in query_lower:
        after_time = after_time or time(17, 0)
    
    # Return None if no time constraints found
    if not filter_days and not after_time and not before_time:
        return None
    
    return TimeFilter(
        days=filter_days if filter_days else None,
        after_time=after_time,
        before_time=before_time
    )


def filter_by_time(courses: list[dict], time_filter: TimeFilter) -> list[dict]:
    """
    Filter a list of courses by time constraints.
    
    Args:
        courses: List of course dictionaries with 'meeting_times' field
        time_filter: TimeFilter with day/time constraints
    
    Returns:
        Filtered list of courses
    """
    if not time_filter:
        return courses
    
    filtered = []
    for course in courses:
        meeting_str = course.get('meeting_times')
        if not meeting_str:
            continue  # Skip courses without meeting times
        
        parsed = parse_meeting_time(meeting_str)
        if parsed and time_filter.matches(parsed):
            filtered.append(course)
    
    return filtered


# Convenience function for the retriever
def apply_time_filter_to_query(query: str, courses: list[dict]) -> tuple[list[dict], Optional[TimeFilter]]:
    """
    Parse time filter from query and apply to courses.
    
    Returns:
        Tuple of (filtered_courses, time_filter_used)
    """
    time_filter = parse_time_query(query)
    if time_filter:
        filtered = filter_by_time(courses, time_filter)
        logger.info(f"Time filter applied: {time_filter} - {len(courses)} -> {len(filtered)} courses")
        return filtered, time_filter
    return courses, None
