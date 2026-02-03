"""Tests for evaluation module."""

import pytest

from backend.evaluation.metrics import (
    RetrievalMetrics,
    AnswerMetrics,
    calculate_precision_at_k,
    calculate_recall_at_k,
    calculate_mrr,
    calculate_ndcg_at_k,
    calculate_retrieval_metrics,
)
from backend.evaluation.llm_judge import LLMJudge, EvaluationResult
from backend.evaluation.evaluator import TestCase, TestResult, EvaluationReport


class TestRetrievalMetrics:
    """Tests for retrieval metrics calculations."""
    
    def test_precision_at_k_perfect(self):
        """Test precision when all retrieved are relevant."""
        retrieved = ["A", "B", "C"]
        relevant = {"A", "B", "C"}
        
        precision = calculate_precision_at_k(retrieved, relevant, k=3)
        assert precision == 1.0
    
    def test_precision_at_k_partial(self):
        """Test precision with partial relevance."""
        retrieved = ["A", "B", "C", "D"]
        relevant = {"A", "C"}
        
        precision = calculate_precision_at_k(retrieved, relevant, k=4)
        assert precision == 0.5  # 2/4
    
    def test_precision_at_k_none_relevant(self):
        """Test precision when no retrieved are relevant."""
        retrieved = ["A", "B", "C"]
        relevant = {"D", "E"}
        
        precision = calculate_precision_at_k(retrieved, relevant, k=3)
        assert precision == 0.0
    
    def test_precision_at_k_empty(self):
        """Test precision with empty input."""
        assert calculate_precision_at_k([], {"A"}, k=3) == 0.0
    
    def test_recall_at_k_perfect(self):
        """Test recall when all relevant are retrieved."""
        retrieved = ["A", "B", "C"]
        relevant = {"A", "B"}
        
        recall = calculate_recall_at_k(retrieved, relevant, k=3)
        assert recall == 1.0
    
    def test_recall_at_k_partial(self):
        """Test recall with partial coverage."""
        retrieved = ["A", "B"]
        relevant = {"A", "B", "C", "D"}
        
        recall = calculate_recall_at_k(retrieved, relevant, k=2)
        assert recall == 0.5  # 2/4
    
    def test_recall_at_k_empty_relevant(self):
        """Test recall with no relevant items."""
        recall = calculate_recall_at_k(["A", "B"], set(), k=2)
        assert recall == 0.0
    
    def test_mrr_first_position(self):
        """Test MRR when relevant is first."""
        retrieved = ["A", "B", "C"]
        relevant = {"A"}
        
        mrr = calculate_mrr(retrieved, relevant)
        assert mrr == 1.0
    
    def test_mrr_second_position(self):
        """Test MRR when relevant is second."""
        retrieved = ["X", "A", "Y"]
        relevant = {"A"}
        
        mrr = calculate_mrr(retrieved, relevant)
        assert mrr == 0.5  # 1/2
    
    def test_mrr_third_position(self):
        """Test MRR when relevant is third."""
        retrieved = ["X", "Y", "A"]
        relevant = {"A"}
        
        mrr = calculate_mrr(retrieved, relevant)
        assert pytest.approx(mrr, 0.01) == 0.333  # 1/3
    
    def test_mrr_not_found(self):
        """Test MRR when relevant not in retrieved."""
        retrieved = ["X", "Y", "Z"]
        relevant = {"A"}
        
        mrr = calculate_mrr(retrieved, relevant)
        assert mrr == 0.0
    
    def test_ndcg_perfect_ranking(self):
        """Test NDCG with perfect ranking."""
        retrieved = ["A", "B", "C"]
        scores = {"A": 1.0, "B": 0.5, "C": 0.25}
        
        ndcg = calculate_ndcg_at_k(retrieved, scores, k=3)
        assert ndcg == 1.0  # Perfect ranking
    
    def test_ndcg_reversed_ranking(self):
        """Test NDCG with reversed ranking."""
        retrieved = ["C", "B", "A"]
        scores = {"A": 1.0, "B": 0.5, "C": 0.25}
        
        ndcg = calculate_ndcg_at_k(retrieved, scores, k=3)
        assert ndcg < 1.0  # Not optimal
    
    def test_combined_metrics(self):
        """Test calculate_retrieval_metrics function."""
        retrieved = ["A", "B", "C", "D", "E"]
        relevant = {"A", "C", "F"}
        
        metrics = calculate_retrieval_metrics(retrieved, relevant, k=5)
        
        assert isinstance(metrics, RetrievalMetrics)
        assert metrics.precision_at_k == 0.4  # 2/5
        assert pytest.approx(metrics.recall_at_k, 0.01) == 0.667  # 2/3
        assert metrics.mrr == 1.0  # A is first
        assert metrics.hit_rate == 1.0  # At least one relevant


class TestAnswerMetrics:
    """Tests for answer metrics."""
    
    def test_answer_metrics_defaults(self):
        """Test default values."""
        metrics = AnswerMetrics()
        assert metrics.relevance == 0.0
        assert metrics.faithfulness == 0.0
        assert metrics.average_score == 0.0
    
    def test_answer_metrics_average(self):
        """Test average score calculation."""
        metrics = AnswerMetrics(
            relevance=0.8,
            faithfulness=0.6,
            completeness=0.7,
            coherence=0.9
        )
        
        expected_avg = (0.8 + 0.6 + 0.7 + 0.9) / 4
        assert pytest.approx(metrics.average_score, 0.01) == expected_avg
    
    def test_answer_metrics_to_dict(self):
        """Test conversion to dictionary."""
        metrics = AnswerMetrics(relevance=0.8, faithfulness=0.6)
        data = metrics.to_dict()
        
        assert "relevance" in data
        assert "faithfulness" in data
        assert "average" in data


class TestTestCase:
    """Tests for TestCase dataclass."""
    
    def test_test_case_creation(self):
        """Test creating a test case."""
        tc = TestCase(
            query="What is machine learning?",
            relevant_course_codes=["CSCI1420", "CSCI1410"]
        )
        
        assert tc.query == "What is machine learning?"
        assert "CSCI1420" in tc.relevant_course_codes
    
    def test_test_case_to_dict(self):
        """Test converting test case to dict."""
        tc = TestCase(
            query="Test query",
            relevant_course_codes=["A", "B"],
            expected_answer_contains=["keyword"]
        )
        
        data = tc.to_dict()
        assert data["query"] == "Test query"
        assert data["relevant_course_codes"] == ["A", "B"]


class TestEvaluationReport:
    """Tests for EvaluationReport."""
    
    def test_empty_report(self):
        """Test report with no results."""
        report = EvaluationReport(test_results=[])
        
        assert report.avg_latency_ms == 0.0
        avg_metrics = report.avg_retrieval_metrics
        assert avg_metrics.precision_at_k == 0.0
    
    def test_report_summary(self):
        """Test generating summary."""
        tc = TestCase(query="Test", relevant_course_codes=["A"])
        result = TestResult(
            test_case=tc,
            retrieved_codes=["A", "B"],
            answer="Test answer",
            context="Test context",
            retrieval_metrics=RetrievalMetrics(precision_at_k=0.5, mrr=1.0),
            latency_ms=100.0
        )
        
        report = EvaluationReport(test_results=[result])
        summary = report.summary()
        
        assert "EVALUATION REPORT" in summary
        assert "Precision@K" in summary
        assert "MRR" in summary


class TestLLMJudge:
    """Tests for LLM Judge."""
    
    def test_judge_initialization(self):
        """Test judge initializes correctly."""
        judge = LLMJudge(use_ollama=True)
        assert judge is not None
        assert judge.use_ollama is True
    
    def test_parse_valid_response(self):
        """Test parsing valid JSON response."""
        judge = LLMJudge()
        
        response = '''
        {
            "relevance": {"score": 4, "reason": "Good"},
            "faithfulness": {"score": 5, "reason": "Great"},
            "completeness": {"score": 3, "reason": "OK"},
            "coherence": {"score": 4, "reason": "Nice"}
        }
        '''
        
        metrics = judge._parse_response(response)
        
        assert metrics.relevance == 0.75  # (4-1)/4
        assert metrics.faithfulness == 1.0  # (5-1)/4
        assert metrics.completeness == 0.5  # (3-1)/4
    
    def test_parse_invalid_response(self):
        """Test parsing invalid response returns defaults."""
        judge = LLMJudge()
        
        metrics = judge._parse_response("not valid json")
        
        # Should return default middle scores
        assert metrics.relevance == 0.5
        assert metrics.faithfulness == 0.5
    
    def test_evaluation_prompt_contains_placeholders(self):
        """Test that evaluation prompt has required placeholders."""
        prompt = LLMJudge.EVALUATION_PROMPT
        
        assert "{question}" in prompt
        assert "{context}" in prompt
        assert "{answer}" in prompt
