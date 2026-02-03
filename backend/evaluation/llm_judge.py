"""
LLM-as-a-Judge evaluation for RAG answers.

This module uses an LLM to evaluate the quality of generated answers
across multiple dimensions:
- Relevance: Does the answer address the question?
- Faithfulness: Is the answer grounded in the provided context?
- Completeness: Does the answer fully address all aspects of the question?
- Coherence: Is the answer well-structured and easy to understand?

References:
- RAGAS: https://github.com/explodinggradients/ragas
- LLM-as-Judge: https://arxiv.org/abs/2306.05685
"""

import json
import logging
import re
from dataclasses import dataclass
from typing import Optional

import requests

from ..config import OLLAMA_BASE_URL, OLLAMA_MODEL, OPENAI_API_KEY, OPENAI_MODEL
from .metrics import AnswerMetrics

logger = logging.getLogger(__name__)


@dataclass
class EvaluationResult:
    """Result of LLM evaluation."""
    
    query: str
    answer: str
    context: str
    metrics: AnswerMetrics
    raw_response: str = ""
    error: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            "query": self.query,
            "answer": self.answer[:200] + "..." if len(self.answer) > 200 else self.answer,
            "metrics": self.metrics.to_dict(),
            "error": self.error
        }


class LLMJudge:
    """
    LLM-based evaluator for RAG answer quality.
    
    Uses an LLM to score answers on multiple dimensions.
    Supports Ollama (local) and OpenAI backends.
    """
    
    EVALUATION_PROMPT = """You are an expert evaluator assessing the quality of an AI assistant's answer.

Given:
- QUESTION: The user's question
- CONTEXT: The retrieved information used to generate the answer
- ANSWER: The AI assistant's response

Evaluate the answer on these criteria (score 1-5, where 5 is best):

1. RELEVANCE: Does the answer directly address the question asked?
   - 5: Perfectly addresses the question
   - 3: Partially addresses the question
   - 1: Does not address the question at all

2. FAITHFULNESS: Is the answer factually grounded in the provided context?
   - 5: All claims are supported by the context
   - 3: Some claims lack support
   - 1: Contains significant unsupported or contradictory claims

3. COMPLETENESS: Does the answer fully address all aspects of the question?
   - 5: Comprehensive answer covering all aspects
   - 3: Covers main points but misses some details
   - 1: Significantly incomplete

4. COHERENCE: Is the answer well-structured, clear, and easy to understand?
   - 5: Excellently written and organized
   - 3: Adequate but could be clearer
   - 1: Confusing or poorly organized

QUESTION: {question}

CONTEXT:
{context}

ANSWER:
{answer}

Respond with a JSON object containing your scores and brief explanations:
{{
    "relevance": {{"score": <1-5>, "reason": "<brief explanation>"}},
    "faithfulness": {{"score": <1-5>, "reason": "<brief explanation>"}},
    "completeness": {{"score": <1-5>, "reason": "<brief explanation>"}},
    "coherence": {{"score": <1-5>, "reason": "<brief explanation>"}}
}}

JSON Response:"""

    def __init__(
        self,
        use_ollama: bool = True,
        ollama_model: str = OLLAMA_MODEL,
        ollama_url: str = OLLAMA_BASE_URL
    ):
        """
        Initialize the LLM Judge.
        
        Args:
            use_ollama: Whether to use Ollama (True) or OpenAI (False)
            ollama_model: Ollama model to use
            ollama_url: Ollama API URL
        """
        self.use_ollama = use_ollama
        self.ollama_model = ollama_model
        self.ollama_url = ollama_url
        
    def evaluate(
        self,
        query: str,
        answer: str,
        context: str
    ) -> EvaluationResult:
        """
        Evaluate an answer using LLM-as-Judge.
        
        Args:
            query: The original user question
            answer: The generated answer to evaluate
            context: The retrieved context used to generate the answer
        
        Returns:
            EvaluationResult with scores and explanations
        """
        prompt = self.EVALUATION_PROMPT.format(
            question=query,
            context=context[:2000],  # Limit context length
            answer=answer
        )
        
        try:
            if self.use_ollama:
                response = self._call_ollama(prompt)
            else:
                response = self._call_openai(prompt)
            
            metrics = self._parse_response(response)
            
            return EvaluationResult(
                query=query,
                answer=answer,
                context=context,
                metrics=metrics,
                raw_response=response
            )
            
        except Exception as e:
            logger.error(f"Evaluation failed: {e}")
            return EvaluationResult(
                query=query,
                answer=answer,
                context=context,
                metrics=AnswerMetrics(),
                error=str(e)
            )
    
    def _call_ollama(self, prompt: str) -> str:
        """Call Ollama API."""
        url = f"{self.ollama_url}/api/generate"
        payload = {
            "model": self.ollama_model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1,  # Low temperature for consistent evaluation
                "num_predict": 500
            }
        }
        
        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()
        return response.json().get("response", "")
    
    def _call_openai(self, prompt: str) -> str:
        """Call OpenAI API."""
        if not OPENAI_API_KEY:
            raise ValueError("OpenAI API key not configured")
        
        try:
            import openai
            client = openai.OpenAI(api_key=OPENAI_API_KEY)
            
            response = client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an expert evaluator. Always respond with valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            return response.choices[0].message.content
        except ImportError:
            raise ValueError("OpenAI package not installed")
    
    def _parse_response(self, response: str) -> AnswerMetrics:
        """Parse LLM response into AnswerMetrics."""
        try:
            # Try to extract JSON from response
            json_match = re.search(r'\{[^{}]*\}', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
            else:
                # Try parsing the whole response as JSON
                data = json.loads(response)
            
            # Extract scores (normalize from 1-5 to 0-1)
            def get_score(key: str) -> float:
                if key in data:
                    score = data[key].get("score", 3) if isinstance(data[key], dict) else data[key]
                    return (score - 1) / 4  # Convert 1-5 to 0-1
                return 0.5  # Default middle score
            
            def get_reason(key: str) -> str:
                if key in data and isinstance(data[key], dict):
                    return data[key].get("reason", "")
                return ""
            
            return AnswerMetrics(
                relevance=get_score("relevance"),
                faithfulness=get_score("faithfulness"),
                completeness=get_score("completeness"),
                coherence=get_score("coherence"),
                relevance_reason=get_reason("relevance"),
                faithfulness_reason=get_reason("faithfulness"),
                completeness_reason=get_reason("completeness")
            )
            
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"Failed to parse evaluation response: {e}")
            # Return default scores
            return AnswerMetrics(
                relevance=0.5,
                faithfulness=0.5,
                completeness=0.5,
                coherence=0.5
            )
    
    def evaluate_batch(
        self,
        examples: list[dict]
    ) -> list[EvaluationResult]:
        """
        Evaluate multiple examples.
        
        Args:
            examples: List of dicts with 'query', 'answer', 'context' keys
        
        Returns:
            List of EvaluationResults
        """
        results = []
        for example in examples:
            result = self.evaluate(
                query=example["query"],
                answer=example["answer"],
                context=example["context"]
            )
            results.append(result)
        return results


# Convenience function for quick evaluation
def evaluate_answer(
    query: str,
    answer: str,
    context: str,
    use_ollama: bool = True
) -> EvaluationResult:
    """
    Quick evaluation of a single answer.
    
    Args:
        query: User question
        answer: Generated answer
        context: Retrieved context
        use_ollama: Whether to use Ollama
    
    Returns:
        EvaluationResult
    """
    judge = LLMJudge(use_ollama=use_ollama)
    return judge.evaluate(query, answer, context)
