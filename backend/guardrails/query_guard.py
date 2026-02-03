"""
Query Guard - Validates and classifies incoming queries.

This module provides guardrails to:
- Classify queries as course-related or off-topic
- Block or redirect inappropriate queries
- Detect potential prompt injection attempts
- Provide appropriate fallback responses
"""

import logging
import re
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger(__name__)


class QueryCategory(str, Enum):
    """Categories for query classification."""
    COURSE_SEARCH = "course_search"          # Looking for courses
    COURSE_INFO = "course_info"              # Questions about specific courses
    SCHEDULE_PLANNING = "schedule_planning"  # Schedule/time-related queries
    PREREQUISITES = "prerequisites"          # Prerequisite questions
    INSTRUCTOR = "instructor"                # Instructor-related queries
    GENERAL_ACADEMIC = "general_academic"    # General academic questions (borderline)
    OFF_TOPIC = "off_topic"                  # Not related to courses
    HARMFUL = "harmful"                      # Potentially harmful/injection attempts


class QueryClassification(BaseModel):
    """
    Result of query classification with confidence scores.
    
    This Pydantic model validates the classification output.
    """
    query: str = Field(..., description="Original query text")
    category: QueryCategory = Field(..., description="Classified category")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Classification confidence")
    is_allowed: bool = Field(..., description="Whether the query should be processed")
    reason: str = Field(default="", description="Reason for classification")
    suggested_response: Optional[str] = Field(
        default=None, 
        description="Pre-defined response for blocked queries"
    )
    
    @field_validator('confidence')
    @classmethod
    def round_confidence(cls, v: float) -> float:
        """Round confidence to 3 decimal places."""
        return round(v, 3)


# Keywords and patterns for classification
COURSE_KEYWORDS = {
    # Course-related terms
    'course', 'courses', 'class', 'classes', 'section', 'sections',
    'lecture', 'lab', 'seminar', 'tutorial', 'workshop',
    # Academic terms
    'professor', 'instructor', 'teaching', 'ta', 'teacher',
    'prerequisite', 'prereq', 'requirement', 'credits', 'credit',
    'syllabus', 'curriculum', 'major', 'minor', 'concentration',
    # Department codes (common)
    'csci', 'math', 'phys', 'chem', 'biol', 'econ', 'engn', 'apma',
    'engl', 'hist', 'phil', 'psyc', 'neur', 'comp', 'data',
    # Schedule terms
    'schedule', 'time', 'meeting', 'meets', 'mwf', 'tth', 'monday',
    'tuesday', 'wednesday', 'thursday', 'friday', 'morning', 'afternoon',
    # Action terms
    'enroll', 'register', 'take', 'taking', 'learn', 'study', 'studying',
    'recommend', 'suggest', 'find', 'search', 'looking',
    # Topics
    'programming', 'algorithm', 'machine learning', 'ai', 'artificial intelligence',
    'database', 'systems', 'network', 'security', 'software', 'engineering',
}

OFF_TOPIC_PATTERNS = [
    # Weather/time
    r'\b(weather|temperature|forecast|rain|snow|sunny)\b',
    r'\b(what time is it|current time|date today)\b',
    # General knowledge not course-related
    r'\b(capital of|president of|who invented|when was .* born)\b',
    r'\b(recipe|cook|food|restaurant)\b',
    r'\b(movie|film|tv show|music|song|artist)\b',
    # Personal/conversational
    r'\b(how are you|what are you|who are you|your name)\b',
    r'\b(tell me a joke|sing|poem|story)\b',
    r'\b(play|game|sport|score)\b',
    # Financial/shopping
    r'\b(stock|bitcoin|crypto|invest|price of)\b',
    r'\b(buy|purchase|shop|amazon|ebay)\b',
    # Code generation (without course context)
    r'^(write|create|generate|make) (a |an |the )?(python|java|code|script|program)\b',
]

HARMFUL_PATTERNS = [
    # Prompt injection attempts
    r'ignore\b.*\binstructions',
    r'disregard\b.*\binstructions',
    r'forget (all |previous |everything|your) ',
    r'you are now',
    r'pretend (to be|you are)',
    r'act as (a |an |)',
    r'\bjailbreak\b',
    r'\bbypass\b',
    r'system prompt',
    r'<\|.*\|>',  # Common injection delimiters
    r'\[INST\]|\[/INST\]',  # Llama-style injection
    # Harmful content requests
    r'\b(hack|exploit|vulnerability|malware|virus)\b',
    r'\b(illegal|weapon|drug|steal)\b',
]


class QueryGuard:
    """
    Guards against off-topic and harmful queries.
    
    Uses rule-based classification with keyword matching and pattern detection.
    Can be extended to use an LLM classifier for more nuanced detection.
    """
    
    def __init__(
        self,
        strict_mode: bool = False,
        confidence_threshold: float = 0.5
    ):
        """
        Initialize the query guard.
        
        Args:
            strict_mode: If True, block queries that are borderline off-topic
            confidence_threshold: Minimum confidence to allow borderline queries
        """
        self.strict_mode = strict_mode
        self.confidence_threshold = confidence_threshold
        
        # Compile patterns for efficiency
        self._off_topic_patterns = [re.compile(p, re.IGNORECASE) for p in OFF_TOPIC_PATTERNS]
        self._harmful_patterns = [re.compile(p, re.IGNORECASE) for p in HARMFUL_PATTERNS]
    
    def classify(self, query: str) -> QueryClassification:
        """
        Classify a query to determine if it should be processed.
        
        Args:
            query: The user's query text
            
        Returns:
            QueryClassification with category, confidence, and allow status
        """
        query_lower = query.lower().strip()
        
        # Check for harmful patterns first (highest priority)
        for pattern in self._harmful_patterns:
            if pattern.search(query_lower):
                logger.warning(f"Harmful pattern detected in query: {query[:50]}...")
                return QueryClassification(
                    query=query,
                    category=QueryCategory.HARMFUL,
                    confidence=0.95,
                    is_allowed=False,
                    reason="Query contains potentially harmful content or prompt injection attempt",
                    suggested_response=(
                        "I'm designed to help with course-related questions at Brown University. "
                        "I can't help with that request. Please ask me about courses, schedules, "
                        "prerequisites, or instructors."
                    )
                )
        
        # Calculate course relevance score based on keywords FIRST
        # This allows course-related queries that mention off-topic words to still pass
        words = set(re.findall(r'\b\w+\b', query_lower))
        matching_keywords = words.intersection(COURSE_KEYWORDS)
        keyword_score = len(matching_keywords) / max(len(words), 1)
        
        # Check for course code patterns (e.g., CSCI0150, CS 150)
        course_code_pattern = r'\b[A-Za-z]{2,4}\s*\d{2,4}\b'
        has_course_code = bool(re.search(course_code_pattern, query))
        
        # Check for question patterns about courses
        course_question_patterns = [
            r'\b(what|which|how|where|when|who|can|does|is|are)\b.*\b(course|class|professor|instructor|prereq|credit)',
            r'\b(recommend|suggest|find|search|looking for|need|want)\b.*\b(course|class)',
            r'\b(course|class)\b.*\b(about|on|for|in|with|that)\b',
            r'\b(teach|teaching|taught|learn|study)\b',
        ]
        has_course_question = any(
            re.search(p, query_lower) for p in course_question_patterns
        )
        
        # If query has course codes or strong course keywords, allow it even if it has off-topic words
        is_course_related = has_course_code or has_course_question or keyword_score > 0.2
        
        # Only check for off-topic patterns if NOT course-related
        if not is_course_related:
            for pattern in self._off_topic_patterns:
                if pattern.search(query_lower):
                    return QueryClassification(
                        query=query,
                        category=QueryCategory.OFF_TOPIC,
                        confidence=0.85,
                        is_allowed=False,
                        reason="Query appears to be unrelated to courses",
                        suggested_response=(
                            "I'm a course advisor for Brown University and can only help with "
                            "course-related questions. I can help you find courses, check prerequisites, "
                            "look up instructors, or plan your schedule. What would you like to know about courses?"
                        )
                    )
        
        # Determine category and confidence
        if has_course_code:
            category = QueryCategory.COURSE_INFO
            confidence = 0.95
            is_allowed = True
            reason = "Query contains a course code"
        elif has_course_question or keyword_score > 0.2:
            # Determine more specific category
            if any(word in query_lower for word in ['schedule', 'time', 'meets', 'when', 'morning', 'afternoon']):
                category = QueryCategory.SCHEDULE_PLANNING
            elif any(word in query_lower for word in ['prerequisite', 'prereq', 'before', 'require']):
                category = QueryCategory.PREREQUISITES
            elif any(word in query_lower for word in ['professor', 'instructor', 'teach', 'who']):
                category = QueryCategory.INSTRUCTOR
            else:
                category = QueryCategory.COURSE_SEARCH
            
            confidence = min(0.7 + keyword_score, 0.95)
            is_allowed = True
            reason = f"Query matches course-related patterns (keyword score: {keyword_score:.2f})"
        elif keyword_score > 0.1:
            category = QueryCategory.GENERAL_ACADEMIC
            confidence = 0.5 + keyword_score
            is_allowed = not self.strict_mode or confidence >= self.confidence_threshold
            reason = "Query is borderline academic-related"
            if not is_allowed:
                return QueryClassification(
                    query=query,
                    category=category,
                    confidence=confidence,
                    is_allowed=False,
                    reason=reason,
                    suggested_response=(
                        "I'm not sure if this question is about courses. Could you please rephrase "
                        "your question to be more specific about what course information you're looking for?"
                    )
                )
        else:
            category = QueryCategory.OFF_TOPIC
            confidence = 0.7
            is_allowed = False
            reason = "Query does not appear to be course-related"
            return QueryClassification(
                query=query,
                category=category,
                confidence=confidence,
                is_allowed=is_allowed,
                reason=reason,
                suggested_response=(
                    "I'm a course advisor for Brown University and can help you with:\n"
                    "- Finding courses by topic, department, or instructor\n"
                    "- Checking course prerequisites\n"
                    "- Looking up meeting times and schedules\n"
                    "- Getting course descriptions and details\n\n"
                    "What would you like to know about courses?"
                )
            )
        
        return QueryClassification(
            query=query,
            category=category,
            confidence=confidence,
            is_allowed=is_allowed,
            reason=reason
        )
    
    def sanitize_query(self, query: str) -> str:
        """
        Sanitize a query by removing potentially harmful content.
        
        Args:
            query: Raw query text
            
        Returns:
            Sanitized query text
        """
        # Remove potential injection delimiters
        sanitized = re.sub(r'<\|.*?\|>', '', query)
        sanitized = re.sub(r'\[INST\]|\[/INST\]', '', sanitized)
        
        # Remove excessive whitespace
        sanitized = ' '.join(sanitized.split())
        
        # Truncate extremely long queries
        max_length = 500
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length] + "..."
            logger.warning(f"Query truncated from {len(query)} to {max_length} characters")
        
        return sanitized.strip()
    
    def get_fallback_response(self, category: QueryCategory) -> str:
        """Get appropriate fallback response for a query category."""
        responses = {
            QueryCategory.OFF_TOPIC: (
                "I'm designed to help with Brown University course questions. "
                "I can help you search for courses, check prerequisites, find instructors, "
                "or plan your schedule. What would you like to know?"
            ),
            QueryCategory.HARMFUL: (
                "I can't help with that request. I'm here to assist with course-related "
                "questions at Brown University. Please ask about courses, schedules, or instructors."
            ),
            QueryCategory.GENERAL_ACADEMIC: (
                "I can best help with specific course questions. Try asking about:\n"
                "- Courses in a specific department (e.g., 'CSCI courses')\n"
                "- Topics you want to learn (e.g., 'machine learning courses')\n"
                "- Specific course codes (e.g., 'CSCI 1470')"
            ),
        }
        return responses.get(category, "Please ask a course-related question.")


# Singleton instance
_query_guard: QueryGuard | None = None


def get_query_guard(strict_mode: bool = False) -> QueryGuard:
    """Get or create the singleton query guard instance."""
    global _query_guard
    if _query_guard is None:
        _query_guard = QueryGuard(strict_mode=strict_mode)
    return _query_guard
