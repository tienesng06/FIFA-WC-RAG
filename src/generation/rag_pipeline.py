"""
rag_pipeline.py — Phase 4: RAG V1.
End-to-end pipeline:
    Question → Retriever → Top-k passages → PromptBuilder → LLM → Answer + Citations
"""
from typing import Dict, Any


class RAGPipelineV1:
    """Standard single-hop RAG pipeline (V1)."""

    def __init__(self, retriever, generator, prompt_builder):
        self.retriever = retriever
        self.generator = generator
        self.prompt_builder = prompt_builder

    def run(self, question: str, top_k: int = 5) -> Dict[str, Any]:
        """Run the full pipeline for a single question.

        Returns dict with keys:
            question, retrieved_passages, prompt, answer, citations
        """
        pass
