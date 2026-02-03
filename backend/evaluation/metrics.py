"""
Retrieval and answer quality metrics for RAG evaluation.

This module provides metrics commonly used to evaluate RAG systems:
- Retrieval metrics: Precision@K, Recall@K, MRR, NDCG
- Answer metrics: Relevance, Faithfulness, Completeness
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class RetrievalMetrics:
    """Metrics for evaluating retrieval quality."""
    
    precision_at_k: float = 0.0  # Fraction of retrieved docs that are relevant
    recall_at_k: float = 0.0     # Fraction of relevant docs that were retrieved
    mrr: float = 0.0             # Mean Reciprocal Rank
    ndcg_at_k: float = 0.0       # Normalized Discounted Cumulative Gain
    hit_rate: float = 0.0        # Whether any relevant doc was retrieved
    
    def to_dict(self) -> dict:
        return {
            "precision_at_k": round(self.precision_at_k, 4),
            "recall_at_k": round(self.recall_at_k, 4),
            "mrr": round(self.mrr, 4),
            "ndcg_at_k": round(self.ndcg_at_k, 4),
            "hit_rate": round(self.hit_rate, 4),
        }


@dataclass
class AnswerMetrics:
    """Metrics for evaluating answer quality."""
    
    relevance: float = 0.0       # How relevant is the answer to the question
    faithfulness: float = 0.0    # Is the answer grounded in retrieved context
    completeness: float = 0.0    # Does the answer fully address the question
    coherence: float = 0.0       # Is the answer well-structured and clear
    
    # Optional detailed feedback
    relevance_reason: str = ""
    faithfulness_reason: str = ""
    completeness_reason: str = ""
    
    def to_dict(self) -> dict:
        return {
            "relevance": round(self.relevance, 4),
            "faithfulness": round(self.faithfulness, 4),
            "completeness": round(self.completeness, 4),
            "coherence": round(self.coherence, 4),
            "average": round(self.average_score, 4),
        }
    
    @property
    def average_score(self) -> float:
        """Calculate average of all metrics."""
        scores = [self.relevance, self.faithfulness, self.completeness, self.coherence]
        return sum(scores) / len(scores) if scores else 0.0


def calculate_precision_at_k(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    k: Optional[int] = None
) -> float:
    """
    Calculate Precision@K.
    
    Precision@K = (# of relevant items in top-K) / K
    
    Args:
        retrieved_ids: List of retrieved document IDs (in order)
        relevant_ids: Set of relevant document IDs
        k: Number of top results to consider (default: all)
    
    Returns:
        Precision score between 0 and 1
    """
    if not retrieved_ids:
        return 0.0
    
    k = k or len(retrieved_ids)
    top_k = retrieved_ids[:k]
    
    relevant_in_top_k = sum(1 for doc_id in top_k if doc_id in relevant_ids)
    return relevant_in_top_k / k


def calculate_recall_at_k(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    k: Optional[int] = None
) -> float:
    """
    Calculate Recall@K.
    
    Recall@K = (# of relevant items in top-K) / (total # of relevant items)
    
    Args:
        retrieved_ids: List of retrieved document IDs (in order)
        relevant_ids: Set of relevant document IDs
        k: Number of top results to consider (default: all)
    
    Returns:
        Recall score between 0 and 1
    """
    if not relevant_ids:
        return 0.0
    
    k = k or len(retrieved_ids)
    top_k = retrieved_ids[:k]
    
    relevant_in_top_k = sum(1 for doc_id in top_k if doc_id in relevant_ids)
    return relevant_in_top_k / len(relevant_ids)


def calculate_mrr(
    retrieved_ids: list[str],
    relevant_ids: set[str]
) -> float:
    """
    Calculate Mean Reciprocal Rank (MRR).
    
    MRR = 1 / (rank of first relevant document)
    
    Args:
        retrieved_ids: List of retrieved document IDs (in order)
        relevant_ids: Set of relevant document IDs
    
    Returns:
        MRR score between 0 and 1
    """
    for rank, doc_id in enumerate(retrieved_ids, start=1):
        if doc_id in relevant_ids:
            return 1.0 / rank
    return 0.0


def calculate_ndcg_at_k(
    retrieved_ids: list[str],
    relevance_scores: dict[str, float],
    k: Optional[int] = None
) -> float:
    """
    Calculate Normalized Discounted Cumulative Gain (NDCG@K).
    
    NDCG accounts for graded relevance and position.
    
    Args:
        retrieved_ids: List of retrieved document IDs (in order)
        relevance_scores: Dict mapping doc_id to relevance score (0-1)
        k: Number of top results to consider
    
    Returns:
        NDCG score between 0 and 1
    """
    import math
    
    if not retrieved_ids or not relevance_scores:
        return 0.0
    
    k = k or len(retrieved_ids)
    top_k = retrieved_ids[:k]
    
    # Calculate DCG
    dcg = 0.0
    for i, doc_id in enumerate(top_k):
        rel = relevance_scores.get(doc_id, 0)
        dcg += rel / math.log2(i + 2)  # +2 because log2(1) = 0
    
    # Calculate ideal DCG (IDCG)
    ideal_rels = sorted(relevance_scores.values(), reverse=True)[:k]
    idcg = sum(rel / math.log2(i + 2) for i, rel in enumerate(ideal_rels))
    
    if idcg == 0:
        return 0.0
    
    return dcg / idcg


def calculate_retrieval_metrics(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    relevance_scores: Optional[dict[str, float]] = None,
    k: Optional[int] = None
) -> RetrievalMetrics:
    """
    Calculate all retrieval metrics.
    
    Args:
        retrieved_ids: List of retrieved document IDs (in order)
        relevant_ids: Set of relevant document IDs
        relevance_scores: Optional dict of graded relevance scores
        k: Number of top results to consider
    
    Returns:
        RetrievalMetrics object with all scores
    """
    k = k or len(retrieved_ids)
    
    # Binary relevance metrics
    precision = calculate_precision_at_k(retrieved_ids, relevant_ids, k)
    recall = calculate_recall_at_k(retrieved_ids, relevant_ids, k)
    mrr = calculate_mrr(retrieved_ids, relevant_ids)
    hit_rate = 1.0 if any(doc_id in relevant_ids for doc_id in retrieved_ids[:k]) else 0.0
    
    # Graded relevance metrics
    if relevance_scores:
        ndcg = calculate_ndcg_at_k(retrieved_ids, relevance_scores, k)
    else:
        # Use binary relevance for NDCG
        binary_scores = {doc_id: 1.0 for doc_id in relevant_ids}
        ndcg = calculate_ndcg_at_k(retrieved_ids, binary_scores, k)
    
    return RetrievalMetrics(
        precision_at_k=precision,
        recall_at_k=recall,
        mrr=mrr,
        ndcg_at_k=ndcg,
        hit_rate=hit_rate
    )
