"""Tests for LLM generator."""

import pytest

from backend.llm import LLMGenerator, get_generator, LangChainGenerator


class TestLLMGenerator:
    """Tests for the LLMGenerator (LangChain-based)."""
    
    def test_generator_is_langchain(self):
        """Test that LLMGenerator is aliased to LangChainGenerator."""
        assert LLMGenerator is LangChainGenerator
    
    def test_generator_initialization(self):
        """Test generator initializes correctly."""
        generator = LLMGenerator()
        assert generator is not None
        assert generator.temperature == 0.7
        assert generator.max_tokens == 500
    
    def test_get_backend_status(self):
        """Test getting backend status."""
        generator = LLMGenerator()
        status = generator.get_backend_status()
        
        assert "active_backend" in status
        assert "temperature" in status
        assert "max_tokens" in status
    
    def test_fallback_generation(self):
        """Test fallback response when no LLM available."""
        generator = LLMGenerator()
        generator._backend_name = "none"
        generator._llm = None
        generator._chain = None
        
        response = generator._generate_fallback(
            query="What is machine learning?",
            context="CSCI1420: Machine Learning - Introduction to ML algorithms"
        )
        
        assert response is not None
        assert len(response) > 0
        assert "CSCI1420" in response or "Machine Learning" in response
    
    def test_generate_returns_string(self):
        """Test that generate returns a string."""
        generator = LLMGenerator()
        
        response = generator.generate(
            query="Test query",
            context="Test context"
        )
        
        assert isinstance(response, str)
        assert len(response) > 0


class TestGetGenerator:
    """Tests for singleton generator."""
    
    def test_get_generator_singleton(self):
        """Test that get_generator returns same instance."""
        gen1 = get_generator()
        gen2 = get_generator()
        
        assert gen1 is gen2
    
    def test_get_generator_is_langchain(self):
        """Test that get_generator returns LangChainGenerator."""
        generator = get_generator()
        assert isinstance(generator, LangChainGenerator)
    
    def test_get_generator_functional(self):
        """Test that singleton generator works."""
        generator = get_generator()
        status = generator.get_backend_status()
        
        assert "active_backend" in status
