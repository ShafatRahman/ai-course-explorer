"""Tests for embedding model."""

import numpy as np
import pytest

from backend.rag.embeddings import EmbeddingModel, get_embedding_model
from backend.models import Course, DataSource


@pytest.fixture(scope="module")
def embedding_model():
    """Create embedding model (shared across tests for efficiency)."""
    return EmbeddingModel()


class TestEmbeddingModel:
    """Tests for EmbeddingModel."""
    
    def test_model_initialization(self, embedding_model):
        """Test that model initializes correctly."""
        assert embedding_model is not None
        assert embedding_model.model_name is not None
    
    def test_embed_text_returns_numpy_array(self, embedding_model):
        """Test that embed_text returns numpy array."""
        embedding = embedding_model.embed_text("test query")
        
        assert isinstance(embedding, np.ndarray)
        assert len(embedding.shape) == 1
        assert embedding.shape[0] > 0
    
    def test_embed_text_dimension(self, embedding_model):
        """Test embedding dimension matches expected."""
        embedding = embedding_model.embed_text("test query")
        
        # MiniLM-L6-v2 produces 384-dim embeddings
        assert embedding.shape[0] == 384
    
    def test_embed_text_dtype(self, embedding_model):
        """Test embedding dtype is float32."""
        embedding = embedding_model.embed_text("test query")
        assert embedding.dtype == np.float32
    
    def test_embed_texts_batch(self, embedding_model):
        """Test batch embedding of multiple texts."""
        texts = ["first text", "second text", "third text"]
        embeddings = embedding_model.embed_texts(texts)
        
        assert isinstance(embeddings, np.ndarray)
        assert embeddings.shape[0] == 3
        assert embeddings.shape[1] == 384
    
    def test_embed_texts_empty_list(self, embedding_model):
        """Test embedding empty list."""
        embeddings = embedding_model.embed_texts([])
        assert len(embeddings) == 0
    
    def test_similar_texts_have_similar_embeddings(self, embedding_model):
        """Test that semantically similar texts have similar embeddings."""
        text1 = "Introduction to machine learning and artificial intelligence"
        text2 = "Basics of AI and ML for beginners"
        text3 = "Advanced organic chemistry laboratory techniques"
        
        emb1 = embedding_model.embed_text(text1)
        emb2 = embedding_model.embed_text(text2)
        emb3 = embedding_model.embed_text(text3)
        
        # Normalize for cosine similarity
        emb1 = emb1 / np.linalg.norm(emb1)
        emb2 = emb2 / np.linalg.norm(emb2)
        emb3 = emb3 / np.linalg.norm(emb3)
        
        # Similar texts should have higher cosine similarity
        sim_12 = np.dot(emb1, emb2)
        sim_13 = np.dot(emb1, emb3)
        
        assert sim_12 > sim_13, "Similar texts should have higher similarity"
    
    def test_embed_course(self, embedding_model):
        """Test embedding a course object."""
        course = Course(
            course_code="CSCI1420",
            title="Machine Learning",
            department="CSCI",
            description="Introduction to machine learning algorithms",
            instructor="Prof. AI"
        )
        
        embedding = embedding_model.embed_course(course.to_dict())
        
        assert isinstance(embedding, np.ndarray)
        assert embedding.shape[0] == 384
    
    def test_embed_courses_batch(self, embedding_model):
        """Test batch embedding of courses."""
        courses = [
            Course(
                course_code="CSCI0150",
                title="Intro to CS",
                department="CSCI"
            ).to_dict(),
            Course(
                course_code="MATH0100",
                title="Calculus",
                department="MATH"
            ).to_dict()
        ]
        
        embeddings = embedding_model.embed_courses(courses)
        
        assert embeddings.shape[0] == 2
        assert embeddings.shape[1] == 384
    
    def test_embed_course_with_missing_fields(self, embedding_model):
        """Test embedding course with minimal fields."""
        course = {"course_code": "TEST001", "title": "Test", "department": "TEST"}
        embedding = embedding_model.embed_course(course)
        
        assert isinstance(embedding, np.ndarray)
        assert embedding.shape[0] == 384


class TestGetEmbeddingModel:
    """Tests for singleton embedding model."""
    
    def test_get_embedding_model_singleton(self):
        """Test that get_embedding_model returns same instance."""
        model1 = get_embedding_model()
        model2 = get_embedding_model()
        
        assert model1 is model2
    
    def test_get_embedding_model_is_functional(self):
        """Test that singleton model works."""
        model = get_embedding_model()
        embedding = model.embed_text("test")
        
        assert len(embedding) == 384
