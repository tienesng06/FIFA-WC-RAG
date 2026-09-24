"""
generator.py — Call LLM and parse structured answer + citations.
"""

from __future__ import annotations
from dataclasses import dataclass, field

# TODO (Phase 4):
#   1. Load API key from environment (OPENAI_API_KEY / ANTHROPIC_API_KEY).
#   2. Send system + user messages to the LLM.
#   3. Parse the model's response to extract:
#        - the answer text
#        - a list of cited chunk_ids (e.g., extracted from [chunk_id] patterns)
#   4. Return a GenerationResult with the full prompt, raw response, parsed
#      answer, and citations.
#   5. Log token usage for cost tracking.


@dataclass
class GenerationResult:
    """Structured output from the LLM for one question."""

    question: str
    answer: str
    cited_chunk_ids: list[str] = field(default_factory=list)
    retrieved_chunk_ids: list[str] = field(default_factory=list)
    prompt: str = ""
    raw_response: str = ""
    model: str = ""
    usage: dict = field(default_factory=dict)   # token counts


class Generator:
    """Wrapper around an LLM API for RAG generation."""

    def __init__(self, model: str = "gpt-4o-mini", temperature: float = 0.0) -> None:
        self.model = model
        self.temperature = temperature

    def generate(self, prompt: str, system: str) -> GenerationResult:
        raise NotImplementedError("TODO: implement LLM generation (Phase 4)")
