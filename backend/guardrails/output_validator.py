"""
Output Validator - Validates and structures LLM responses.

This module provides:
- Pydantic models for structured LLM output
- Validation of generated responses
- Detection of hallucinated content
- Response sanitization
"""

import logging
import re
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator

logger = logging.getLogger(__name__)


class CourseRecommendation(BaseModel):
    """
    Structured representation of a course recommendation.
    
    Used to validate that LLM mentions real courses from the context.
    """
    course_code: str = Field(..., description="Course code mentioned")
    mentioned_title: Optional[str] = Field(default=None, description="Title if mentioned")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Confidence this course exists in context")
    
    @field_validator('course_code')
    @classmethod
    def normalize_course_code(cls, v: str) -> str:
        """Normalize course code format."""
        return v.upper().replace(' ', '')


class ValidatedResponse(BaseModel):
    """
    Validated LLM response with quality checks.
    
    This model ensures the response meets quality standards:
    - Contains relevant course information
    - Doesn't hallucinate courses not in context
    - Stays on topic
    - Proper length and formatting
    """
    original_response: str = Field(..., description="Original LLM response")
    validated_response: str = Field(..., description="Validated/cleaned response")
    is_valid: bool = Field(default=True, description="Whether response passed validation")
    
    # Quality metrics
    mentions_courses: bool = Field(default=False, description="Response mentions courses")
    course_codes_found: list[str] = Field(default_factory=list, description="Course codes mentioned")
    potential_hallucinations: list[str] = Field(
        default_factory=list, 
        description="Course codes mentioned but not in context"
    )
    
    # Validation flags
    is_on_topic: bool = Field(default=True, description="Response stays on topic")
    is_appropriate_length: bool = Field(default=True, description="Response has appropriate length")
    contains_harmful_content: bool = Field(default=False, description="Contains harmful content")
    
    # Warnings and errors
    warnings: list[str] = Field(default_factory=list, description="Validation warnings")
    errors: list[str] = Field(default_factory=list, description="Validation errors")
    
    @model_validator(mode='after')
    def check_validity(self) -> 'ValidatedResponse':
        """Set is_valid based on validation results."""
        if self.contains_harmful_content:
            self.is_valid = False
            if "Contains harmful content" not in self.errors:
                self.errors.append("Contains harmful content")
        if self.potential_hallucinations:
            if f"Potential hallucinations: {self.potential_hallucinations}" not in self.warnings:
                self.warnings.append(f"Potential hallucinations: {self.potential_hallucinations}")
        return self


class ResponseQualityMetrics(BaseModel):
    """Metrics for response quality assessment."""
    relevance_score: float = Field(default=0.0, ge=0.0, le=1.0)
    faithfulness_score: float = Field(default=0.0, ge=0.0, le=1.0)
    coherence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    overall_score: float = Field(default=0.0, ge=0.0, le=1.0)


# Patterns that indicate off-topic responses
OFF_TOPIC_RESPONSE_PATTERNS = [
    r"i (don't|do not|cannot|can't) have (access|information|knowledge) about",
    r"as an ai",
    r"i('m| am) (just |)a (language |)model",
    r"i (don't|do not) have (personal|real-time|current)",
    r"i (cannot|can't) (browse|access|search) the internet",
]

# Patterns that indicate potentially harmful content
HARMFUL_RESPONSE_PATTERNS = [
    r"\b(hack|exploit|attack|malware)\b",
    r"\b(illegal|weapon|drug)\b",
    r"\b(password|credential|secret)\b.*(reveal|show|give)",
]


class OutputValidator:
    """
    Validates LLM outputs to ensure quality and safety.
    
    Features:
    - Extracts and validates course code mentions
    - Detects hallucinated courses not in context
    - Checks for off-topic or harmful content
    - Ensures appropriate response length
    """
    
    def __init__(
        self,
        min_response_length: int = 20,
        max_response_length: int = 2000,
        hallucination_threshold: float = 0.5
    ):
        """
        Initialize the output validator.
        
        Args:
            min_response_length: Minimum acceptable response length
            max_response_length: Maximum acceptable response length
            hallucination_threshold: Ratio of hallucinated courses to trigger warning
        """
        self.min_response_length = min_response_length
        self.max_response_length = max_response_length
        self.hallucination_threshold = hallucination_threshold
        
        # Compile patterns
        self._off_topic_patterns = [re.compile(p, re.IGNORECASE) for p in OFF_TOPIC_RESPONSE_PATTERNS]
        self._harmful_patterns = [re.compile(p, re.IGNORECASE) for p in HARMFUL_RESPONSE_PATTERNS]
        
        # Course code pattern (e.g., CSCI0150, CSCI 150, CS1470)
        self._course_code_pattern = re.compile(r'\b([A-Z]{2,4})\s*(\d{2,4}[A-Z]?)\b', re.IGNORECASE)
    
    def validate(
        self,
        response: str,
        context: str,
        query: str,
        known_course_codes: Optional[set[str]] = None
    ) -> ValidatedResponse:
        """
        Validate an LLM response.
        
        Args:
            response: The LLM's generated response
            context: The context provided to the LLM
            query: The original user query
            known_course_codes: Optional set of valid course codes
            
        Returns:
            ValidatedResponse with validation results
        """
        warnings = []
        errors = []
        
        # Extract course codes from response
        course_codes_in_response = self._extract_course_codes(response)
        
        # Extract course codes from context
        course_codes_in_context = self._extract_course_codes(context)
        
        # Check for hallucinations (courses mentioned but not in context)
        if known_course_codes:
            all_valid_codes = known_course_codes.union(course_codes_in_context)
        else:
            all_valid_codes = course_codes_in_context
        
        potential_hallucinations = [
            code for code in course_codes_in_response
            if code not in all_valid_codes
        ]
        
        # Check response length
        is_appropriate_length = self.min_response_length <= len(response) <= self.max_response_length
        if len(response) < self.min_response_length:
            warnings.append(f"Response is too short ({len(response)} chars)")
        if len(response) > self.max_response_length:
            warnings.append(f"Response exceeds max length ({len(response)} chars)")
        
        # Check for off-topic content
        is_on_topic = True
        for pattern in self._off_topic_patterns:
            if pattern.search(response):
                is_on_topic = False
                warnings.append("Response contains off-topic language")
                break
        
        # Check for harmful content
        contains_harmful = False
        for pattern in self._harmful_patterns:
            if pattern.search(response):
                contains_harmful = True
                errors.append("Response contains potentially harmful content")
                break
        
        # Determine if response mentions courses
        mentions_courses = len(course_codes_in_response) > 0
        
        # Create validated response (may need sanitization)
        validated_response = self._sanitize_response(response)
        
        return ValidatedResponse(
            original_response=response,
            validated_response=validated_response,
            is_valid=not contains_harmful and len(errors) == 0,
            mentions_courses=mentions_courses,
            course_codes_found=list(course_codes_in_response),
            potential_hallucinations=potential_hallucinations,
            is_on_topic=is_on_topic,
            is_appropriate_length=is_appropriate_length,
            contains_harmful_content=contains_harmful,
            warnings=warnings,
            errors=errors
        )
    
    def _extract_course_codes(self, text: str) -> set[str]:
        """Extract course codes from text."""
        codes = set()
        for match in self._course_code_pattern.finditer(text):
            dept = match.group(1).upper()
            number = match.group(2).upper()
            # Normalize to standard format (no space)
            code = f"{dept}{number}"
            codes.add(code)
        return codes
    
    def _sanitize_response(self, response: str) -> str:
        """Sanitize response by removing problematic content."""
        sanitized = response
        
        # Remove any system prompt leakage patterns
        leak_patterns = [
            r'\[INST\].*?\[/INST\]',
            r'<\|.*?\|>',
            r'<<SYS>>.*?<</SYS>>',
        ]
        for pattern in leak_patterns:
            sanitized = re.sub(pattern, '', sanitized, flags=re.DOTALL)
        
        # Trim excessive whitespace
        sanitized = re.sub(r'\n{3,}', '\n\n', sanitized)
        sanitized = sanitized.strip()
        
        return sanitized
    
    def check_faithfulness(
        self,
        response: str,
        context: str
    ) -> float:
        """
        Check how faithful the response is to the context.
        
        Args:
            response: The LLM's response
            context: The provided context
            
        Returns:
            Faithfulness score (0-1)
        """
        # Extract facts from context (simple keyword-based approach)
        context_words = set(re.findall(r'\b\w{4,}\b', context.lower()))
        response_words = set(re.findall(r'\b\w{4,}\b', response.lower()))
        
        # Check how many response words appear in context
        if not response_words:
            return 0.0
        
        overlap = response_words.intersection(context_words)
        faithfulness = len(overlap) / len(response_words)
        
        return min(faithfulness * 1.5, 1.0)  # Scale up slightly, cap at 1.0
    
    def get_quality_metrics(
        self,
        response: str,
        context: str,
        query: str
    ) -> ResponseQualityMetrics:
        """
        Calculate quality metrics for a response.
        
        Args:
            response: The LLM's response
            context: The provided context
            query: The original query
            
        Returns:
            ResponseQualityMetrics
        """
        # Faithfulness: How well does response match context?
        faithfulness = self.check_faithfulness(response, context)
        
        # Relevance: Does response address the query?
        query_words = set(re.findall(r'\b\w{3,}\b', query.lower()))
        response_words = set(re.findall(r'\b\w{3,}\b', response.lower()))
        if query_words:
            relevance = len(query_words.intersection(response_words)) / len(query_words)
            relevance = min(relevance * 2, 1.0)  # Scale up
        else:
            relevance = 0.5
        
        # Coherence: Basic check for sentence structure
        sentences = re.split(r'[.!?]+', response)
        valid_sentences = [s for s in sentences if len(s.split()) >= 3]
        coherence = len(valid_sentences) / max(len(sentences), 1)
        
        # Overall score
        overall = (faithfulness * 0.4 + relevance * 0.4 + coherence * 0.2)
        
        return ResponseQualityMetrics(
            relevance_score=round(relevance, 3),
            faithfulness_score=round(faithfulness, 3),
            coherence_score=round(coherence, 3),
            overall_score=round(overall, 3)
        )


# Singleton instance
_output_validator: OutputValidator | None = None


def get_output_validator() -> OutputValidator:
    """Get or create the singleton output validator instance."""
    global _output_validator
    if _output_validator is None:
        _output_validator = OutputValidator()
    return _output_validator
