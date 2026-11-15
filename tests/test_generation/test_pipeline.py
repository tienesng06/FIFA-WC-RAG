"""Integration tests: V1 and V2 write compatible prediction records.

Week 5 evaluation reads V1 record fields; V2 must keep every one of them so the
same scripts can score V1-on-V2 and V2-on-V2 runs (PLAN Week 6, step 4).
"""

import pytest

import scripts.run_rag as run_rag
from src.generation.prompt_builder import PromptBuilder
from src.generation.rag_pipeline import RAGPipelineV1
from src.generation.rag_pipeline_v2 import RAGPipelineV2

PASSAGES = {
    "Who won in 1998 and 2010?": ["1998_c1", "x_c9"],
    "Who won the 1998 FIFA World Cup?": ["1998_c1"],
    "Who won the 2010 FIFA World Cup?": ["2010_c1"],
}


class Retriever:
    def retrieve(self, query, top_k=5):
        return [{"chunk_id": c, "doc_id": c.split("_")[0], "text": f"text {c}", "score": 1.0}
                for c in PASSAGES.get(query, [])[:top_k]]


class Generator:
    def generate(self, prompt, passages):
        ids = [p["chunk_id"] for p in passages]
        cites = [c for c in ("1998_c1", "2010_c1") if c in ids]
        answer = " ".join(f"Fact [{c}]." for c in cites) or PromptBuilder.ABSTENTION
        return {"answer": answer, "citations": cites, "raw_response": "{}", "metadata": {}}


class Decomposer:
    def decompose(self, question):
        return {"sub_questions": ["Who won the 1998 FIFA World Cup?", "Who won the 2010 FIFA World Cup?"]}


Q = "Who won in 1998 and 2010?"


def test_v2_record_keeps_every_v1_field():
    v1 = RAGPipelineV1(Retriever(), Generator(), PromptBuilder()).run(Q)
    v2 = RAGPipelineV2(Retriever(), Generator(), PromptBuilder(), Decomposer()).run(Q)
    assert v1["status"] == v2["status"] == "success"
    assert set(v1) <= set(v2)
    assert set(v2) - set(v1) == {"pipeline", "pipeline_version", "decomposition", "retrieval_queries",
                                 "sub_question_retrievals", "evidence_stats"}


def test_v2_finds_evidence_v1_misses():
    v1 = RAGPipelineV1(Retriever(), Generator(), PromptBuilder()).run(Q)
    v2 = RAGPipelineV2(Retriever(), Generator(), PromptBuilder(), Decomposer()).run(Q)
    assert v1["citations"] == ["1998_c1"]
    assert v2["citations"] == ["1998_c1", "2010_c1"]
    assert [p["chunk_id"] for p in v2["retrieved_passages"]] == ["1998_c1", "2010_c1", "x_c9"]


def test_runner_rejects_mismatched_sub_question_limits():
    run_rag.check_v2_settings({"v2": {"max_sub_questions": 4},
                               "decomposition": {"params": {"max_sub_questions": 4}}})
    run_rag.check_v2_settings({"v2": {}})
    with pytest.raises(ValueError, match="differs"):
        run_rag.check_v2_settings({"v2": {"max_sub_questions": 3},
                                   "decomposition": {"params": {"max_sub_questions": 4}}})
