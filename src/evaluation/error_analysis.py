"""
error_analysis.py — Phase 6.
Classifies incorrect examples into failure categories:
  - Retrieval errors  (passage not retrieved, lexical mismatch, chunk boundary, …)
  - Generation errors (hallucination, model ignores evidence, …)
  - Citation errors   (wrong citation, missing citation, partial support, …)

Produces the error-analysis table:
  | Retrieval | Answer | Citation | Interpretation |
"""
from typing import List, Dict, Any


def classify_example(example: Dict[str, Any]) -> str:
    """Return the failure category for a single QA example."""
    pass


def build_error_table(examples: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Build the retrieval × answer × citation cross-table."""
    pass
