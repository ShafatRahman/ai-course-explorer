"""Tests for the time parsing utilities."""

import pytest
from datetime import time

from backend.utils.time_parser import (
    parse_meeting_time,
    parse_time_query,
    filter_by_time,
    TimeFilter,
    ParsedMeetingTime,
)


class TestParseMeetingTime:
    """Tests for parsing meeting time strings."""
    
    def test_parse_mwf_morning(self):
        """Test parsing MWF morning class."""
        result = parse_meeting_time("MWF 10:00-10:50am")
        assert result is not None
        assert result.days == ['M', 'W', 'F']
        assert result.start_time == time(10, 0)
        assert result.end_time == time(10, 50)
    
    def test_parse_tth_afternoon(self):
        """Test parsing TTh afternoon class."""
        result = parse_meeting_time("TTh 2:30-3:50pm")
        assert result is not None
        assert result.days == ['T', 'Th']
        assert result.start_time == time(14, 30)
        assert result.end_time == time(15, 50)
    
    def test_parse_friday_only(self):
        """Test parsing Friday-only class."""
        result = parse_meeting_time("F 3:00-5:30pm")
        assert result is not None
        assert result.days == ['F']
        assert result.start_time == time(15, 0)
        assert result.end_time == time(17, 30)
    
    def test_parse_morning_am(self):
        """Test parsing morning class with am."""
        result = parse_meeting_time("TTh 9:00-10:20am")
        assert result is not None
        assert result.start_time == time(9, 0)
        assert result.end_time == time(10, 20)
    
    def test_parse_empty_string(self):
        """Test parsing empty string returns None."""
        assert parse_meeting_time("") is None
        assert parse_meeting_time(None) is None
    
    def test_meets_on_day(self):
        """Test checking if course meets on a specific day."""
        result = parse_meeting_time("MWF 10:00-10:50am")
        assert result.meets_on_day('M') is True
        assert result.meets_on_day('W') is True
        assert result.meets_on_day('F') is True
        assert result.meets_on_day('T') is False
        assert result.meets_on_day('Th') is False
    
    def test_meets_after(self):
        """Test checking if course meets after a time."""
        result = parse_meeting_time("TTh 2:30-3:50pm")
        assert result.meets_after(time(14, 0)) is True  # After 2pm
        assert result.meets_after(time(14, 30)) is True  # At exactly 2:30pm
        assert result.meets_after(time(15, 0)) is False  # After 3pm


class TestParseTimeQuery:
    """Tests for parsing time constraints from queries."""
    
    def test_parse_friday_query(self):
        """Test parsing Friday from query."""
        result = parse_time_query("courses on Fridays")
        assert result is not None
        assert 'F' in result.days
    
    def test_parse_after_time(self):
        """Test parsing 'after 3pm' from query."""
        result = parse_time_query("courses after 3pm")
        assert result is not None
        assert result.after_time == time(15, 0)
    
    def test_parse_friday_after_3pm(self):
        """Test parsing combined day and time."""
        result = parse_time_query("courses on Fridays after 3pm")
        assert result is not None
        assert 'F' in result.days
        assert result.after_time == time(15, 0)
    
    def test_parse_morning(self):
        """Test parsing 'morning' keyword."""
        result = parse_time_query("morning classes")
        assert result is not None
        assert result.before_time == time(12, 0)
    
    def test_parse_afternoon(self):
        """Test parsing 'afternoon' keyword."""
        result = parse_time_query("afternoon classes")
        assert result is not None
        assert result.after_time == time(12, 0)
        assert result.before_time == time(17, 0)
    
    def test_parse_mwf(self):
        """Test parsing MWF keyword."""
        result = parse_time_query("MWF classes")
        assert result is not None
        assert set(result.days) == {'M', 'W', 'F'}
    
    def test_parse_no_time_filter(self):
        """Test query with no time constraints returns None."""
        result = parse_time_query("machine learning courses")
        assert result is None


class TestFilterByTime:
    """Tests for filtering courses by time."""
    
    @pytest.fixture
    def sample_courses(self):
        """Sample courses for testing."""
        return [
            {"course_code": "CSCI0150", "meeting_times": "MWF 10:00-10:50am", "title": "Intro CS"},
            {"course_code": "CSCI1420", "meeting_times": "TTh 1:00-2:20pm", "title": "Machine Learning"},
            {"course_code": "DATA1030", "meeting_times": "F 3:00-5:30pm", "title": "Data Science"},
            {"course_code": "PHIL0990", "meeting_times": "MWF 1:00-1:50pm", "title": "Metaphysics"},
            {"course_code": "APMA2680", "meeting_times": "TTh 9:00-10:20am", "title": "Scientific Computing"},
        ]
    
    def test_filter_friday_only(self, sample_courses):
        """Test filtering for Friday courses."""
        time_filter = TimeFilter(days=['F'])
        result = filter_by_time(sample_courses, time_filter)
        
        # MWF and F courses should match
        codes = [c["course_code"] for c in result]
        assert "DATA1030" in codes  # F only
        assert "CSCI0150" in codes  # MWF
        assert "PHIL0990" in codes  # MWF
        assert "CSCI1420" not in codes  # TTh
    
    def test_filter_after_3pm(self, sample_courses):
        """Test filtering for courses after 3pm."""
        time_filter = TimeFilter(after_time=time(15, 0))
        result = filter_by_time(sample_courses, time_filter)
        
        codes = [c["course_code"] for c in result]
        assert "DATA1030" in codes  # 3:00pm - matches
        assert "CSCI0150" not in codes  # 10:00am
        assert "CSCI1420" not in codes  # 1:00pm
    
    def test_filter_friday_after_3pm(self, sample_courses):
        """Test filtering for Friday courses after 3pm."""
        time_filter = TimeFilter(days=['F'], after_time=time(15, 0))
        result = filter_by_time(sample_courses, time_filter)
        
        codes = [c["course_code"] for c in result]
        assert codes == ["DATA1030"]  # Only DATA1030 is on Friday at 3pm+
    
    def test_filter_morning(self, sample_courses):
        """Test filtering for morning courses."""
        time_filter = TimeFilter(before_time=time(12, 0))
        result = filter_by_time(sample_courses, time_filter)
        
        codes = [c["course_code"] for c in result]
        assert "CSCI0150" in codes  # 10:00am
        assert "APMA2680" in codes  # 9:00am
        assert "CSCI1420" not in codes  # 1:00pm
    
    def test_filter_none_returns_all(self, sample_courses):
        """Test that None filter returns all courses."""
        result = filter_by_time(sample_courses, None)
        assert len(result) == len(sample_courses)


class TestTimeFilterMatches:
    """Tests for TimeFilter.matches() method."""
    
    def test_matches_day(self):
        """Test matching by day."""
        parsed = ParsedMeetingTime(
            days=['M', 'W', 'F'],
            start_time=time(10, 0),
            end_time=time(10, 50),
            raw="MWF 10:00-10:50am"
        )
        
        filter_fri = TimeFilter(days=['F'])
        assert filter_fri.matches(parsed) is True
        
        filter_tue = TimeFilter(days=['T'])
        assert filter_tue.matches(parsed) is False
    
    def test_matches_time(self):
        """Test matching by time."""
        parsed = ParsedMeetingTime(
            days=['T', 'Th'],
            start_time=time(14, 30),
            end_time=time(15, 50),
            raw="TTh 2:30-3:50pm"
        )
        
        filter_after_2 = TimeFilter(after_time=time(14, 0))
        assert filter_after_2.matches(parsed) is True
        
        filter_after_3 = TimeFilter(after_time=time(15, 0))
        assert filter_after_3.matches(parsed) is False  # 2:30 is not >= 3:00
