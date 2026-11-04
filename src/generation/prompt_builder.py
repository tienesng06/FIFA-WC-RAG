"""
prompt_builder.py — Phase 4.
Constructs the generation prompt from a question and retrieved passages.
The prompt instructs the LLM to:
  1. Answer only using the supplied evidence.
  2. Cite the supporting passage(s) for each factual claim.
  3. Declare uncertainty when evidence is insufficient.
"""
from typing import List, Dict, Any


class PromptBuilder:
    """Builds the LLM prompt for citation-aware RAG generation."""

    def build(self, question: str, passages: List[Dict[str, Any]]) -> str:
        pass
