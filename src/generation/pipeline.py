"""
pipeline.py — End-to-end RAG pipeline (retriever + generator).

Usage:
    from src.generation.pipeline import RAGPipeline
    from src.retrieval.bm25 import BM25Retriever

    retriever = BM25Retriever()
    retriever.index("data/corpus/corpus.jsonl")

    pipeline = RAGPipeline(retriever=retriever)
    result = pipeline.run("Which country hosted the 2010 FIFA World Cup?")
    print(result.answer)
"""

from __future__ import annotations
from src.retrieval.base import BaseRetriever
from .generator import Generator, GenerationResult

# TODO (Phase 4):
#   1. Retrieve top-k passages for the question.
#   2. Build the prompt (src.generation.prompt.build_prompt).
#   3. Call generator.generate() and attach retrieved_chunk_ids.
#   4. Return a GenerationResult with all logged fields.


class RAGPipeline:
    """Combines a retriever and a generator into a single callable pipeline."""

    def __init__(
        self,
        retriever: BaseRetriever,
        generator: Generator | None = None,
        top_k: int = 5,
    ) -> None:
        self.retriever = retriever
        self.generator = generator or Generator()
        self.top_k = top_k

    def run(self, question: str) -> GenerationResult:
        """Run the full RAG pipeline for a single *question*."""
        raise NotImplementedError("TODO: implement RAG pipeline (Phase 4)")
