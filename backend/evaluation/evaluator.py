"""
RAG Pipeline Evaluator.

This module provides end-to-end evaluation of the RAG pipeline,
combining retrieval metrics with answer quality metrics.

Usage:
    evaluator = RAGEvaluator()
    report = evaluator.evaluate_pipeline(test_cases)
    print(report.summary())
"""

import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from .metrics import (
    RetrievalMetrics,
    AnswerMetrics,
    calculate_retrieval_metrics,
)
from .llm_judge import LLMJudge, EvaluationResult

logger = logging.getLogger(__name__)


@dataclass
class TestCase:
    """A single test case for evaluation."""
    
    query: str
    relevant_course_codes: list[str]  # Ground truth relevant courses
    expected_answer_contains: list[str] = field(default_factory=list)  # Keywords expected in answer
    
    def to_dict(self) -> dict:
        return {
            "query": self.query,
            "relevant_course_codes": self.relevant_course_codes,
            "expected_answer_contains": self.expected_answer_contains
        }


@dataclass
class TestResult:
    """Result of evaluating a single test case."""
    
    test_case: TestCase
    retrieved_codes: list[str]
    answer: str
    context: str
    retrieval_metrics: RetrievalMetrics
    answer_metrics: Optional[AnswerMetrics] = None
    latency_ms: float = 0.0
    error: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            "query": self.test_case.query,
            "retrieved_codes": self.retrieved_codes,
            "relevant_codes": self.test_case.relevant_course_codes,
            "retrieval_metrics": self.retrieval_metrics.to_dict(),
            "answer_metrics": self.answer_metrics.to_dict() if self.answer_metrics else None,
            "latency_ms": round(self.latency_ms, 2),
            "error": self.error
        }


@dataclass
class EvaluationReport:
    """Complete evaluation report for the RAG pipeline."""
    
    test_results: list[TestResult]
    timestamp: datetime = field(default_factory=datetime.utcnow)
    config: dict = field(default_factory=dict)
    
    @property
    def avg_retrieval_metrics(self) -> RetrievalMetrics:
        """Calculate average retrieval metrics across all tests."""
        if not self.test_results:
            return RetrievalMetrics()
        
        n = len(self.test_results)
        return RetrievalMetrics(
            precision_at_k=sum(r.retrieval_metrics.precision_at_k for r in self.test_results) / n,
            recall_at_k=sum(r.retrieval_metrics.recall_at_k for r in self.test_results) / n,
            mrr=sum(r.retrieval_metrics.mrr for r in self.test_results) / n,
            ndcg_at_k=sum(r.retrieval_metrics.ndcg_at_k for r in self.test_results) / n,
            hit_rate=sum(r.retrieval_metrics.hit_rate for r in self.test_results) / n,
        )
    
    @property
    def avg_answer_metrics(self) -> Optional[AnswerMetrics]:
        """Calculate average answer metrics across all tests."""
        results_with_answer = [r for r in self.test_results if r.answer_metrics]
        if not results_with_answer:
            return None
        
        n = len(results_with_answer)
        return AnswerMetrics(
            relevance=sum(r.answer_metrics.relevance for r in results_with_answer) / n,
            faithfulness=sum(r.answer_metrics.faithfulness for r in results_with_answer) / n,
            completeness=sum(r.answer_metrics.completeness for r in results_with_answer) / n,
            coherence=sum(r.answer_metrics.coherence for r in results_with_answer) / n,
        )
    
    @property
    def avg_latency_ms(self) -> float:
        """Calculate average latency."""
        if not self.test_results:
            return 0.0
        return sum(r.latency_ms for r in self.test_results) / len(self.test_results)
    
    def summary(self) -> str:
        """Generate a human-readable summary."""
        lines = [
            "=" * 60,
            "RAG PIPELINE EVALUATION REPORT",
            "=" * 60,
            f"Timestamp: {self.timestamp.isoformat()}",
            f"Test Cases: {len(self.test_results)}",
            "",
            "RETRIEVAL METRICS (averaged)",
            "-" * 40,
        ]
        
        avg_ret = self.avg_retrieval_metrics
        lines.extend([
            f"  Precision@K:  {avg_ret.precision_at_k:.4f}",
            f"  Recall@K:     {avg_ret.recall_at_k:.4f}",
            f"  MRR:          {avg_ret.mrr:.4f}",
            f"  NDCG@K:       {avg_ret.ndcg_at_k:.4f}",
            f"  Hit Rate:     {avg_ret.hit_rate:.4f}",
        ])
        
        avg_ans = self.avg_answer_metrics
        if avg_ans:
            lines.extend([
                "",
                "ANSWER QUALITY METRICS (averaged)",
                "-" * 40,
                f"  Relevance:    {avg_ans.relevance:.4f}",
                f"  Faithfulness: {avg_ans.faithfulness:.4f}",
                f"  Completeness: {avg_ans.completeness:.4f}",
                f"  Coherence:    {avg_ans.coherence:.4f}",
                f"  Average:      {avg_ans.average_score:.4f}",
            ])
        
        lines.extend([
            "",
            "PERFORMANCE",
            "-" * 40,
            f"  Avg Latency:  {self.avg_latency_ms:.2f} ms",
            "",
            "=" * 60,
        ])
        
        return "\n".join(lines)
    
    def to_dict(self) -> dict:
        """Convert report to dictionary."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "num_tests": len(self.test_results),
            "avg_retrieval_metrics": self.avg_retrieval_metrics.to_dict(),
            "avg_answer_metrics": self.avg_answer_metrics.to_dict() if self.avg_answer_metrics else None,
            "avg_latency_ms": round(self.avg_latency_ms, 2),
            "test_results": [r.to_dict() for r in self.test_results],
            "config": self.config
        }
    
    def save(self, path: Path):
        """Save report to JSON file."""
        with open(path, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
        logger.info(f"Saved evaluation report to {path}")


class RAGEvaluator:
    """
    End-to-end evaluator for the RAG pipeline.
    
    Evaluates both retrieval quality and answer quality.
    """
    
    def __init__(
        self,
        retriever=None,
        generator=None,
        llm_judge: Optional[LLMJudge] = None,
        evaluate_answers: bool = True
    ):
        """
        Initialize the evaluator.
        
        Args:
            retriever: HybridRetriever instance (or will be loaded)
            generator: LLMGenerator instance (or will be loaded)
            llm_judge: LLMJudge for answer evaluation
            evaluate_answers: Whether to evaluate answer quality (slower)
        """
        self.retriever = retriever
        self.generator = generator
        self.llm_judge = llm_judge or LLMJudge() if evaluate_answers else None
        self.evaluate_answers = evaluate_answers
    
    def _ensure_components(self):
        """Lazy-load components if not provided."""
        if self.retriever is None:
            from ..rag import get_retriever
            self.retriever = get_retriever()
        
        if self.generator is None and self.evaluate_answers:
            from ..llm import get_generator
            self.generator = get_generator()
    
    def evaluate_single(
        self,
        test_case: TestCase,
        top_k: int = 5
    ) -> TestResult:
        """
        Evaluate a single test case.
        
        Args:
            test_case: The test case to evaluate
            top_k: Number of results to retrieve
        
        Returns:
            TestResult with metrics
        """
        self._ensure_components()
        
        start_time = time.time()
        error = None
        answer = ""
        context = ""
        retrieved_codes = []
        
        try:
            # Retrieval
            results = self.retriever.search(test_case.query, top_k=top_k)
            retrieved_codes = [r["course_code"] for r in results]
            context = self.retriever.format_context(results)
            
            # Generation (if evaluating answers)
            if self.evaluate_answers and self.generator:
                answer = self.generator.generate(test_case.query, context)
            
        except Exception as e:
            logger.error(f"Error evaluating test case: {e}")
            error = str(e)
        
        latency_ms = (time.time() - start_time) * 1000
        
        # Calculate retrieval metrics
        relevant_set = set(test_case.relevant_course_codes)
        retrieval_metrics = calculate_retrieval_metrics(
            retrieved_ids=retrieved_codes,
            relevant_ids=relevant_set,
            k=top_k
        )
        
        # Calculate answer metrics (if enabled)
        answer_metrics = None
        if self.evaluate_answers and self.llm_judge and answer and not error:
            eval_result = self.llm_judge.evaluate(
                query=test_case.query,
                answer=answer,
                context=context
            )
            answer_metrics = eval_result.metrics
        
        return TestResult(
            test_case=test_case,
            retrieved_codes=retrieved_codes,
            answer=answer,
            context=context,
            retrieval_metrics=retrieval_metrics,
            answer_metrics=answer_metrics,
            latency_ms=latency_ms,
            error=error
        )
    
    def evaluate_pipeline(
        self,
        test_cases: list[TestCase],
        top_k: int = 5
    ) -> EvaluationReport:
        """
        Evaluate the full pipeline on multiple test cases.
        
        Args:
            test_cases: List of test cases
            top_k: Number of results to retrieve per query
        
        Returns:
            EvaluationReport with aggregated metrics
        """
        logger.info(f"Evaluating {len(test_cases)} test cases...")
        
        results = []
        for i, test_case in enumerate(test_cases, 1):
            logger.info(f"Evaluating test case {i}/{len(test_cases)}: {test_case.query[:50]}...")
            result = self.evaluate_single(test_case, top_k=top_k)
            results.append(result)
        
        report = EvaluationReport(
            test_results=results,
            config={
                "top_k": top_k,
                "evaluate_answers": self.evaluate_answers,
                "num_test_cases": len(test_cases)
            }
        )
        
        logger.info("Evaluation complete!")
        return report


# Pre-defined test cases for the course search system
DEFAULT_TEST_CASES = [
    TestCase(
        query="What machine learning courses are available?",
        relevant_course_codes=["CSCI1420", "CSCI1410", "DATA1030"],
        expected_answer_contains=["machine learning", "CSCI1420"]
    ),
    TestCase(
        query="Who teaches CSCI0150?",
        relevant_course_codes=["CSCI0150"],
        expected_answer_contains=["CSCI0150", "instructor"]
    ),
    TestCase(
        query="Find introductory computer science courses",
        relevant_course_codes=["CSCI0150", "CSCI0170", "CSCI0190", "CSCI0111"],
        expected_answer_contains=["introduction", "computer science"]
    ),
    TestCase(
        query="Philosophy courses about metaphysics or reality",
        relevant_course_codes=["PHIL0990", "PHIL1710"],
        expected_answer_contains=["philosophy", "metaphysics"]
    ),
    TestCase(
        query="What are the prerequisites for CSCI1420?",
        relevant_course_codes=["CSCI1420"],
        expected_answer_contains=["prerequisite", "CSCI1420"]
    ),
]


def run_evaluation(
    test_cases: Optional[list[TestCase]] = None,
    evaluate_answers: bool = True,
    output_path: Optional[Path] = None
) -> EvaluationReport:
    """
    Run evaluation with default or custom test cases.
    
    Args:
        test_cases: Custom test cases (or use defaults)
        evaluate_answers: Whether to evaluate answer quality
        output_path: Path to save report
    
    Returns:
        EvaluationReport
    """
    test_cases = test_cases or DEFAULT_TEST_CASES
    
    evaluator = RAGEvaluator(evaluate_answers=evaluate_answers)
    report = evaluator.evaluate_pipeline(test_cases)
    
    print(report.summary())
    
    if output_path:
        report.save(output_path)
    
    return report
