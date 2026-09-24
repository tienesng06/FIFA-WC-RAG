"""
prompt.py — Build RAG prompts from retrieved passages.

The prompt instructs the LLM to:
  1. Answer ONLY using the supplied evidence passages.
  2. Cite the passage ID(s) supporting each factual claim.
  3. State "I cannot determine the answer from the provided evidence."
     if the evidence is insufficient.
"""

from __future__ import annotations
from src.retrieval.base import RetrievedPassage

SYSTEM_PROMPT = """\
You are a precise question-answering assistant. You will be given a question and
a set of evidence passages retrieved from Wikipedia. Your task is to:

1. Answer the question using ONLY the provided evidence passages.
2. After each factual claim, cite the supporting passage using its ID in square
   brackets, e.g. [passage_id].
3. If the evidence passages do not contain enough information to answer the
   question, respond with: "I cannot determine the answer from the provided evidence."

Do not use any information from your own memory or training data.
"""


def build_prompt(question: str, passages: list[RetrievedPassage]) -> str:
    """
    Construct the user-turn message containing the evidence and question.

    Format:
        Evidence:
        [chunk_id_1] <title> — <section>
        <text>

        [chunk_id_2] ...

        Question: <question>
        Answer:
    """
    # TODO (Phase 4): format passages and inject into prompt template.
    raise NotImplementedError("TODO: implement prompt builder (Phase 4)")
