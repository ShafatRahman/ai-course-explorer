"""
FastAPI backend for the AI Course Explorer.

Endpoints:
- POST /query: Search courses and generate answers
- GET /health: Health check
- GET /stats: Get index statistics
- GET /departments: Get list of departments
- GET /evaluate: Get evaluation metrics
"""

import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .config import API_HOST, API_PORT, COURSES_FILE, DEFAULT_TOP_K, LOG_LEVEL
from .rag import HybridRetriever, VectorStore, get_retriever, get_vector_store
from .llm import LLMGenerator, get_generator
from .guardrails import (
    get_query_guard, 
    get_output_validator,
    QueryCategory,
)

# Configure logging with file output
try:
    from .utils.logging_config import setup_logging, get_log_dir
    log_info = setup_logging(level=LOG_LEVEL, log_to_file=True)
    logger = logging.getLogger(__name__)
    logger.info(f"Logs will be written to: {log_info.get('log_dir', 'console only')}")
except ImportError:
    # Fallback to basic logging
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)

# Query logging
query_logs: list[dict] = []
MAX_QUERY_LOGS = 1000


# Pydantic models
class QueryRequest(BaseModel):
    """Request model for course queries."""
    q: str = Field(..., description="The search query or question")
    department: Optional[str] = Field(None, description="Filter by department code")
    source: Optional[str] = Field(None, description="Filter by source: CAB, Bulletin, Both, or All")
    top_k: int = Field(DEFAULT_TOP_K, ge=1, le=20, description="Number of results to return")


class CourseResult(BaseModel):
    """Model for a single course result."""
    course_code: str
    title: str
    department: str
    similarity: float
    source: str
    instructor: Optional[str] = None
    meeting_times: Optional[str] = None
    prerequisites: Optional[str] = None
    description: Optional[str] = None


class QueryResponse(BaseModel):
    """Response model for course queries."""
    answer: str
    courses: list[CourseResult]
    latency_ms: float
    query: str


class StatsResponse(BaseModel):
    """Response model for index statistics."""
    total_courses: int
    sources: dict[str, int]
    departments: int
    index_size: int


class EvaluateResponse(BaseModel):
    """Response model for evaluation metrics."""
    total_queries: int
    avg_latency_ms: float
    recent_queries: list[dict]


# Startup/shutdown logic
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown."""
    # Startup
    logger.info("Starting AI Course Explorer API...")

    # Initialize components
    vector_store = get_vector_store()

    # Load or build index
    if not vector_store.load():
        logger.info("Building index from course data...")
        # Try to load courses from file
        if COURSES_FILE.exists():
            with open(COURSES_FILE, 'r') as f:
                courses = json.load(f)
            vector_store.build_index(courses)
            vector_store.save()
            logger.info(f"Index built with {len(courses)} courses")
        else:
            logger.warning("No course data found. Run ETL pipeline first.")

    # Initialize retriever (builds BM25 index)
    retriever = get_retriever()

    # Check LLM status
    generator = get_generator()
    status = generator.get_backend_status()
    logger.info(f"LLM backend: {status['active_backend']}")

    yield

    # Shutdown
    logger.info("Shutting down AI Course Explorer API...")


# Create FastAPI app
app = FastAPI(
    title="AI Course Explorer",
    description="RAG-powered course search for Brown University",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.get("/stats", response_model=StatsResponse)
async def get_stats():
    """Get index statistics."""
    vector_store = get_vector_store()
    stats = vector_store.get_stats()
    return StatsResponse(**stats)


@app.get("/departments")
async def get_departments():
    """Get list of available departments."""
    vector_store = get_vector_store()
    departments = vector_store.get_departments()
    return {"departments": departments}


@app.get("/llm-status")
async def get_llm_status():
    """Get LLM backend status."""
    generator = get_generator()
    return generator.get_backend_status()


@app.post("/query", response_model=QueryResponse)
async def query_courses(request: QueryRequest):
    """
    Search for courses and generate an answer.

    This endpoint performs hybrid search (semantic + keyword) and uses
    an LLM to generate a natural language answer.
    
    Guardrails:
    - Query classification to block off-topic/harmful queries
    - Output validation to ensure response quality
    """
    start_time = time.time()
    
    # Initialize guardrails
    query_guard = get_query_guard()
    output_validator = get_output_validator()

    # Sanitize and classify the query
    sanitized_query = query_guard.sanitize_query(request.q)
    classification = query_guard.classify(sanitized_query)
    
    logger.info(
        f"Query: {sanitized_query[:50]}... | "
        f"Category: {classification.category.value} | "
        f"Confidence: {classification.confidence:.2f} | "
        f"Allowed: {classification.is_allowed}"
    )
    
    # Handle blocked queries
    if not classification.is_allowed:
        latency_ms = (time.time() - start_time) * 1000
        
        # Log blocked query
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "query": request.q,
            "department": request.department,
            "source": request.source,
            "num_results": 0,
            "latency_ms": latency_ms,
            "blocked": True,
            "block_reason": classification.reason,
            "category": classification.category.value
        }
        query_logs.append(log_entry)
        if len(query_logs) > MAX_QUERY_LOGS:
            query_logs.pop(0)
        
        logger.info(f"Query blocked: {classification.reason}")
        
        return QueryResponse(
            answer=classification.suggested_response or query_guard.get_fallback_response(classification.category),
            courses=[],
            latency_ms=latency_ms,
            query=request.q
        )

    # Get retriever and generator
    retriever = get_retriever()
    generator = get_generator()

    # Check if index is loaded
    if not retriever.vector_store.courses:
        raise HTTPException(
            status_code=503,
            detail="Course index not loaded. Please run the ETL pipeline first."
        )
    
    # Get known course codes for hallucination detection
    known_course_codes = {c['course_code'] for c in retriever.vector_store.courses}

    # Perform hybrid search
    results = retriever.search(
        query=sanitized_query,
        top_k=request.top_k,
        department=request.department,
        source=request.source
    )

    if not results:
        # No results found
        answer = f"I couldn't find any courses matching your query: '{sanitized_query}'"
        if request.department:
            answer += f" in department {request.department}"
        answer += ". Please try a different search term or browse by department."
    else:
        # Format context and generate answer
        context = retriever.format_context(results)
        raw_answer = generator.generate(sanitized_query, context)
        
        # Validate the LLM output
        validation = output_validator.validate(
            response=raw_answer,
            context=context,
            query=sanitized_query,
            known_course_codes=known_course_codes
        )
        
        # Log validation results
        if validation.warnings:
            logger.warning(f"Response validation warnings: {validation.warnings}")
        if validation.potential_hallucinations:
            logger.warning(f"Potential hallucinations detected: {validation.potential_hallucinations}")
        
        # Use validated response
        answer = validation.validated_response

    # Calculate latency
    latency_ms = (time.time() - start_time) * 1000

    # Format course results
    course_results = [
        CourseResult(
            course_code=r['course_code'],
            title=r.get('title', ''),
            department=r.get('department', ''),
            similarity=r.get('similarity', 0),
            source=r.get('source', 'Unknown'),
            instructor=r.get('instructor'),
            meeting_times=r.get('meeting_times'),
            prerequisites=r.get('prerequisites'),
            description=r.get('description', '')[:500] if r.get('description') else None
        )
        for r in results
    ]

    # Log query for evaluation
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "query": request.q,
        "department": request.department,
        "source": request.source,
        "num_results": len(results),
        "latency_ms": latency_ms,
        "category": classification.category.value,
        "blocked": False
    }
    query_logs.append(log_entry)
    if len(query_logs) > MAX_QUERY_LOGS:
        query_logs.pop(0)

    logger.info(f"Query completed in {latency_ms:.2f}ms, {len(results)} results")

    return QueryResponse(
        answer=answer,
        courses=course_results,
        latency_ms=latency_ms,
        query=request.q
    )


@app.get("/evaluate", response_model=EvaluateResponse)
async def get_evaluation_metrics():
    """Get evaluation metrics for the API."""
    if not query_logs:
        return EvaluateResponse(
            total_queries=0,
            avg_latency_ms=0,
            recent_queries=[]
        )

    total_queries = len(query_logs)
    avg_latency = sum(q['latency_ms'] for q in query_logs) / total_queries
    recent = query_logs[-10:][::-1]  # Last 10, most recent first

    return EvaluateResponse(
        total_queries=total_queries,
        avg_latency_ms=avg_latency,
        recent_queries=recent
    )


@app.post("/build-index")
async def build_index():
    """Rebuild the search index from course data."""
    if not COURSES_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Course data file not found. Run ETL pipeline first."
        )

    with open(COURSES_FILE, 'r') as f:
        courses = json.load(f)

    vector_store = get_vector_store()
    vector_store.build_index(courses)
    vector_store.save()

    return {
        "status": "success",
        "message": f"Index rebuilt with {len(courses)} courses"
    }


class EvaluationRequest(BaseModel):
    """Request model for RAG evaluation."""
    queries: list[dict] = Field(
        default=None,
        description="Custom test cases. Each dict should have 'query' and 'relevant_course_codes'"
    )
    evaluate_answers: bool = Field(
        default=False,
        description="Whether to evaluate answer quality using LLM (slower)"
    )
    top_k: int = Field(default=5, ge=1, le=20, description="Number of results per query")


@app.post("/run-evaluation")
async def run_rag_evaluation(request: EvaluationRequest):
    """
    Run RAG pipeline evaluation.
    
    Evaluates retrieval quality (precision, recall, MRR) and optionally
    answer quality (relevance, faithfulness, completeness) using LLM-as-judge.
    """
    from .evaluation import RAGEvaluator, TestCase
    from .evaluation.evaluator import DEFAULT_TEST_CASES
    
    # Use provided test cases or defaults
    if request.queries:
        test_cases = [
            TestCase(
                query=tc["query"],
                relevant_course_codes=tc.get("relevant_course_codes", [])
            )
            for tc in request.queries
        ]
    else:
        test_cases = DEFAULT_TEST_CASES
    
    # Run evaluation
    evaluator = RAGEvaluator(evaluate_answers=request.evaluate_answers)
    report = evaluator.evaluate_pipeline(test_cases, top_k=request.top_k)
    
    return {
        "summary": {
            "num_tests": len(report.test_results),
            "avg_latency_ms": round(report.avg_latency_ms, 2),
            "retrieval_metrics": report.avg_retrieval_metrics.to_dict(),
            "answer_metrics": report.avg_answer_metrics.to_dict() if report.avg_answer_metrics else None
        },
        "test_results": [r.to_dict() for r in report.test_results]
    }


@app.post("/evaluate-answer")
async def evaluate_single_answer(
    query: str,
    answer: str,
    context: str
):
    """
    Evaluate a single answer using LLM-as-judge.
    
    Returns quality scores for relevance, faithfulness, completeness, and coherence.
    """
    from .evaluation import LLMJudge
    
    judge = LLMJudge()
    result = judge.evaluate(query=query, answer=answer, context=context)
    
    if result.error:
        raise HTTPException(status_code=500, detail=result.error)
    
    return {
        "metrics": result.metrics.to_dict(),
        "details": {
            "relevance_reason": result.metrics.relevance_reason,
            "faithfulness_reason": result.metrics.faithfulness_reason,
            "completeness_reason": result.metrics.completeness_reason
        }
    }


# Entry point for running directly
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=API_HOST, port=API_PORT)
