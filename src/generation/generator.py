"""
generator.py — Phase 4.
Calls the LLM API (or local model) and returns the generated answer with citations.
Logs: retrieved passage IDs, retrieval scores, prompt/context, answer, citations.
"""
from typing import List, Dict, Any


class Generator:
    """Wraps an LLM API call for citation-aware answer generation."""

    def generate(
        self,
        prompt: str,
        passages: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Return dict with keys: answer, citations, raw_response."""
        pass
