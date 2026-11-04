"""Unit tests for error classification and the three-way cross-table."""

import json

import pytest

from src.evaluation.error_analysis import (
    build_error_table, build_examples, classify_example, failures,
    first_relevant_rank, per_category_table, retrieval_hit,
)


@pytest.mark.parametrize("hit, answer, citation, expected", [
    (True, "correct", "fully_supported", "success"),
    (True, "correct", "partially_supported", "citation_error"),
    (True, "correct", "uncited", "citation_error"),
    (False, "correct", "fully_supported", "correct_without_gold_retrieval"),
    (False, "abstained", "no_claims", "retrieval_failure_abstained"),
    (False, "partial", "fully_supported", "retrieval_failure_partial_answer"),
    (False, "incorrect", "unsupported", "retrieval_failure_hallucination"),
    (True, "abstained", "no_claims", "generation_failure_missed_evidence"),
    (True, "incorrect", "unsupported", "generation_failure"),
    (True, "error", "no_claims", "pipeline_error"),
])
def test_classify_example(hit, answer, citation, expected):
    example = {"retrieval_hit": hit, "answer_label": answer, "citation_label": citation}
    assert classify_example(example) == expected


QUESTIONS = {
    "q1": {"id": "q1", "question_type": "champion", "gold_answer": "A",
           "gold_passages": ["g1"], "acceptable_passages": ["g1", "g2"]},
    "q2": {"id": "q2", "question_type": "score", "gold_answer": "B", "gold_passages": ["g3"]},
}


def record(qid, retrieved, answer="x", status="success", retriever="bm25"):
    return {"question_id": qid, "answer": answer, "status": status,
            "retrieved_passages": [{"chunk_id": c} for c in retrieved],
            "run_metadata": {"retriever": retriever}}


def test_retrieval_hit_uses_acceptable_then_gold_passages():
    assert retrieval_hit(record("q1", ["x", "g2"]), QUESTIONS["q1"])
    assert first_relevant_rank(record("q1", ["x", "g2"]), QUESTIONS["q1"]) == 2
    assert not retrieval_hit(record("q2", ["g1"]), QUESTIONS["q2"])
    assert first_relevant_rank(record("q2", []), QUESTIONS["q2"]) is None


def test_build_examples_joins_annotations_and_root_causes():
    predictions = [record("q1", ["g1"]), record("q2", ["x"])]
    citations = [
        {"question_id": "q1", "answer_label": "correct",
         "claims": [{"claim": "A", "citations": ["g1"], "support": {"g1": 2}}]},
        {"question_id": "q2", "answer_label": "abstained", "claims": []},
    ]
    causes = {("run", "q2"): {"root_cause": "R-YEAR-DRIFT", "notes": "n", "first_relevant_rank_top100": 8}}
    examples = build_examples(predictions, QUESTIONS, citations, causes, run_id="run")
    assert [e["category"] for e in examples] == ["success", "retrieval_failure_abstained"]
    assert examples[1]["root_cause"] == "R-YEAR-DRIFT"
    assert examples[1]["first_relevant_rank_top100"] == 8
    assert [e["question_id"] for e in failures(examples)] == ["q2"]

    with pytest.raises(ValueError, match="no citation annotation"):
        build_examples(predictions, QUESTIONS, citations[:1], run_id="run")


def test_pipeline_error_overrides_annotation_label():
    citations = [{"question_id": "q1", "answer_label": "error", "claims": []}]
    example = build_examples([record("q1", [], status="error")], QUESTIONS, citations)[0]
    assert example["category"] == "pipeline_error"


def test_cross_table_counts_per_retriever():
    examples = [
        {"retrieval_hit": True, "answer_label": "correct", "citation_label": "fully_supported",
         "retriever": "bm25", "question_type": "champion", "category": "success"},
        {"retrieval_hit": True, "answer_label": "correct", "citation_label": "fully_supported",
         "retriever": "dense", "question_type": "champion", "category": "success"},
        {"retrieval_hit": False, "answer_label": "abstained", "citation_label": "no_claims",
         "retriever": "dense", "question_type": "score", "category": "retrieval_failure_abstained"},
    ]
    rows = build_error_table(examples)
    assert rows[0] == {"retrieval": "hit", "answer": "correct", "citation": "fully_supported",
                       "interpretation": "Grounded success", "bm25": 1, "dense": 1, "total": 2}
    assert rows[1]["retrieval"] == "miss" and rows[1]["bm25"] == 0 and rows[1]["dense"] == 1
    assert build_error_table([]) == []

    per_type = {(r["question_type"], r["retriever"]): r for r in per_category_table(examples)}
    assert per_type[("score", "dense")]["abstained"] == 1.0
    assert per_type[("champion", "bm25")]["success"] == 1.0


def test_committed_error_labels_use_known_codes():
    with open("benchmark/annotations/v1_error_analysis.json", encoding="utf-8") as file:
        labels = json.load(file)
    codes = set(labels["taxonomy"])
    assert all(item["root_cause"] in codes for item in labels["items"])
    assert sum(item["kind"] == "failure" for item in labels["items"]) >= 18
    keys = [(item["run_id"], item["question_id"]) for item in labels["items"]]
    assert len(keys) == len(set(keys))
