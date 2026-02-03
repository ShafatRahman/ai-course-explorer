"""Basic integration tests for the AI Course Explorer."""

import json
from pathlib import Path

import pytest


class TestProjectStructure:
    """Tests to verify project structure is correct."""
    
    def test_sample_data_exists(self):
        """Test that sample data file exists and is valid JSON."""
        data_file = Path(__file__).parent.parent / "data" / "sample_courses.json"
        assert data_file.exists(), "Sample data file should exist"
        
        with open(data_file) as f:
            data = json.load(f)
        
        assert isinstance(data, list), "Data should be a list"
        assert len(data) > 0, "Data should not be empty"
    
    def test_sample_data_schema(self):
        """Test that sample data follows the expected schema."""
        data_file = Path(__file__).parent.parent / "data" / "sample_courses.json"
        
        with open(data_file) as f:
            courses = json.load(f)
        
        required_fields = ["course_code", "title", "department", "description", "source"]
        
        for course in courses:
            for field in required_fields:
                assert field in course, f"Course should have '{field}' field"
    
    def test_config_exists(self):
        """Test that config module exists and has required settings."""
        from backend.config import (
            EMBEDDING_MODEL,
            DEFAULT_TOP_K,
            HYBRID_ALPHA,
            DATA_DIR,
            COURSES_FILE
        )
        
        assert EMBEDDING_MODEL is not None
        assert DEFAULT_TOP_K > 0
        assert 0 <= HYBRID_ALPHA <= 1
        assert DATA_DIR is not None
        assert COURSES_FILE is not None
    
    def test_all_packages_importable(self):
        """Test that all main packages can be imported."""
        from backend import etl
        from backend import rag
        from backend import llm
        from backend import models
        
        assert etl is not None
        assert rag is not None
        assert llm is not None
        assert models is not None


class TestModuleExports:
    """Tests that modules export expected symbols."""
    
    def test_etl_exports(self):
        """Test ETL package exports."""
        from backend.etl import (
            CABScraper,
            BulletinScraper,
            ETLPipeline,
            FileStorage,
            BaseScraper,
            BaseStorage
        )
        
        assert CABScraper is not None
        assert BulletinScraper is not None
        assert ETLPipeline is not None
        assert FileStorage is not None
    
    def test_rag_exports(self):
        """Test RAG package exports."""
        from backend.rag import (
            EmbeddingModel,
            VectorStore,
            HybridRetriever,
            get_embedding_model,
            get_vector_store,
            get_retriever
        )
        
        assert EmbeddingModel is not None
        assert VectorStore is not None
        assert HybridRetriever is not None
    
    def test_llm_exports(self):
        """Test LLM package exports."""
        from backend.llm import LLMGenerator, get_generator
        
        assert LLMGenerator is not None
        assert get_generator is not None
    
    def test_models_exports(self):
        """Test models module exports."""
        from backend.models import (
            Course,
            DataSource,
            CourseSearchResult,
            QueryRequest,
            QueryResponse
        )
        
        assert Course is not None
        assert DataSource is not None


class TestEndToEndFlow:
    """Integration tests for the full data flow."""
    
    @pytest.mark.slow
    def test_build_and_search_flow(self, sample_courses_list, temp_data_dir):
        """Test building index and searching."""
        from backend.rag.vector_store import VectorStore
        
        # Build index
        store = VectorStore(
            index_path=temp_data_dir / "test.faiss",
            metadata_path=temp_data_dir / "test_meta.json"
        )
        store.build_index(sample_courses_list)
        
        # Search
        results = store.search("machine learning", top_k=2)
        
        assert len(results) > 0
        assert "CSCI1420" in [r["course_code"] for r in results]
    
    @pytest.mark.slow
    def test_retriever_flow(self, sample_courses_list, temp_data_dir):
        """Test full retriever flow with context formatting."""
        from backend.rag.vector_store import VectorStore
        from backend.rag.retriever import HybridRetriever
        
        # Setup
        store = VectorStore(
            index_path=temp_data_dir / "test.faiss",
            metadata_path=temp_data_dir / "test_meta.json"
        )
        store.build_index(sample_courses_list)
        retriever = HybridRetriever(vector_store=store)
        
        # Search and format
        results = retriever.search("programming courses", top_k=3)
        context = retriever.format_context(results)
        
        assert len(results) > 0
        assert isinstance(context, str)
        assert len(context) > 0
