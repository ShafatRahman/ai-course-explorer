#!/usr/bin/env python3
"""
Script to run RAG pipeline evaluation.

Usage:
    python scripts/run_evaluation.py                    # Run with defaults
    python scripts/run_evaluation.py --no-llm          # Skip LLM answer evaluation
    python scripts/run_evaluation.py --output eval.json # Save report to file
"""

import argparse
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.evaluation import RAGEvaluator, EvaluationReport, TestCase
from backend.evaluation.evaluator import DEFAULT_TEST_CASES, run_evaluation


def main():
    parser = argparse.ArgumentParser(description="Run RAG pipeline evaluation")
    parser.add_argument(
        '--no-llm', 
        action='store_true', 
        help="Skip LLM-based answer evaluation (faster)"
    )
    parser.add_argument(
        '--output', '-o',
        type=str,
        default=None,
        help="Output path for evaluation report JSON"
    )
    parser.add_argument(
        '--top-k',
        type=int,
        default=5,
        help="Number of results to retrieve per query"
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help="Verbose logging"
    )
    
    args = parser.parse_args()
    
    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 60)
    print("RAG PIPELINE EVALUATION")
    print("=" * 60)
    print(f"Evaluate answers: {not args.no_llm}")
    print(f"Top-K: {args.top_k}")
    print(f"Test cases: {len(DEFAULT_TEST_CASES)}")
    print("=" * 60)
    print()
    
    # Run evaluation
    output_path = Path(args.output) if args.output else None
    
    try:
        report = run_evaluation(
            test_cases=DEFAULT_TEST_CASES,
            evaluate_answers=not args.no_llm,
            output_path=output_path
        )
        
        # Print individual results
        print("\n" + "=" * 60)
        print("INDIVIDUAL TEST RESULTS")
        print("=" * 60)
        
        for i, result in enumerate(report.test_results, 1):
            print(f"\n--- Test {i}: {result.test_case.query[:50]}... ---")
            print(f"Retrieved: {result.retrieved_codes}")
            print(f"Relevant:  {result.test_case.relevant_course_codes}")
            print(f"Precision: {result.retrieval_metrics.precision_at_k:.3f}")
            print(f"Recall:    {result.retrieval_metrics.recall_at_k:.3f}")
            print(f"MRR:       {result.retrieval_metrics.mrr:.3f}")
            if result.answer_metrics:
                print(f"Answer Quality: {result.answer_metrics.average_score:.3f}")
            if result.error:
                print(f"ERROR: {result.error}")
        
        return 0
        
    except Exception as e:
        logging.error(f"Evaluation failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
