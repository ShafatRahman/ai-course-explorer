"""Tests for LangChain generator."""

import pytest

from backend.llm.generator import (
    LangChainGenerator,
    get_langchain_generator,
    SYSTEM_PROMPT,
    COURSE_QUERY_TEMPLATE,
)


class TestLangChainGenerator:
    """Tests for LangChainGenerator."""
    
    def test_initialization(self):
        """Test generator initializes correctly."""
        generator = LangChainGenerator()
        assert generator is not None
        assert generator.temperature == 0.7
        assert generator.max_tokens == 500
    
    def test_initialization_with_params(self):
        """Test generator with custom parameters."""
        generator = LangChainGenerator(
            temperature=0.5,
            max_tokens=300,
            streaming=True
        )
        assert generator.temperature == 0.5
        assert generator.max_tokens == 300
        assert generator.streaming is True
    
    def test_preferred_backend_auto(self):
        """Test auto backend detection."""
        generator = LangChainGenerator(preferred_backend="auto")
        assert generator.preferred_backend == "auto"
    
    def test_get_backend_status(self):
        """Test getting backend status."""
        generator = LangChainGenerator()
        status = generator.get_backend_status()
        
        assert "active_backend" in status
        assert "temperature" in status
        assert "max_tokens" in status
        assert "streaming_enabled" in status
    
    def test_fallback_generation(self):
        """Test fallback response when no LLM available."""
        generator = LangChainGenerator()
        generator._backend_name = "none"
        generator._llm = None
        generator._chain = None
        
        response = generator._generate_fallback(
            query="What is machine learning?",
            context="CSCI1420: Machine Learning course"
        )
        
        assert "CSCI1420" in response
        assert "Machine Learning" in response
    
    def test_generate_without_llm(self):
        """Test generate returns fallback when no LLM."""
        generator = LangChainGenerator(preferred_backend="nonexistent")
        
        response = generator.generate(
            query="Test query",
            context="Test context"
        )
        
        # Should return fallback response
        assert response is not None
        assert len(response) > 0


class TestPromptTemplate:
    """Tests for prompt templates."""
    
    def test_system_prompt_exists(self):
        """Test system prompt is defined."""
        assert SYSTEM_PROMPT is not None
        assert "Brown University" in SYSTEM_PROMPT
        assert "academic advisor" in SYSTEM_PROMPT.lower()
    
    def test_course_query_template(self):
        """Test course query template has required variables."""
        # Get input variables from the template
        input_vars = COURSE_QUERY_TEMPLATE.input_variables
        
        assert "context" in input_vars
        assert "query" in input_vars
    
    def test_template_formatting(self):
        """Test template can be formatted."""
        messages = COURSE_QUERY_TEMPLATE.format_messages(
            context="CSCI0150: Intro to CS",
            query="What is this course about?"
        )
        
        assert len(messages) == 2  # System + Human
        assert "CSCI0150" in messages[1].content
        assert "What is this course about?" in messages[1].content


class TestSingleton:
    """Tests for singleton pattern."""
    
    def test_get_langchain_generator_singleton(self):
        """Test that get_langchain_generator returns same instance."""
        gen1 = get_langchain_generator()
        gen2 = get_langchain_generator()
        
        assert gen1 is gen2
    
    def test_singleton_is_functional(self):
        """Test that singleton generator works."""
        generator = get_langchain_generator()
        status = generator.get_backend_status()
        
        assert "active_backend" in status
