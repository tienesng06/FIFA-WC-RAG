"""V2 scorer: all-support evidence metrics, outcome categories, run compatibility."""
import pytest

from scripts.evaluate_v2 import categorise, check_runs, evidence_scores, score_run

Q = {"id": "q1", "question": "?", "question_type": "comparison", "num_hops": 1,
     "gold_answer": "France", "accepted_answers": ["France"],
     "gold_passages": ["a_1", "b_1"], "gold_documents": ["a", "b"]}


def passages(*ids):
    return [{"chunk_id": i, "doc_id": i.split("_")[0]} for i in ids]


def test_evidence_scores_require_every_gold_passage():
    row = evidence_scores(Q, passages("a_1", "x_1", "a_2"), [5, 10], depth=5)
    assert row["any_gold_passage"] == 1.0 and row["all_gold_passages"] == 0.0
    assert row["gold_passage_coverage"] == 0.5 and row["gold_document_coverage"] == 0.5
    assert row["all_gold_passages@5"] == 0.0 and row["all_gold_passages@10"] is None
    full = evidence_scores(Q, passages("x_1", "b_1", "a_1"), [2, 5], depth=10)
    assert full["all_gold_passages"] == 1.0 and full["all_gold_passages@2"] == 0.0
    assert full["all_gold_documents@5"] == 1.0


def test_evidence_scores_reject_duplicates_and_handle_empty():
    with pytest.raises(ValueError, match="dedupe"):
        evidence_scores(Q, passages("a_1", "a_1"), [5], depth=5)
    empty = evidence_scores(Q, [], [5], depth=5)
    assert empty["all_gold_passages@5"] == 0.0 and empty["n_evidence"] == 0


def test_categorise():
    assert categorise(False, "correct", "fully_supported") == "success"
    assert categorise(True, "correct", "partially_supported") == "citation_error"
    assert categorise(True, "abstained", "no_claims") == "over_abstention"
    assert categorise(True, "incorrect", "fully_supported") == "reasoning_failure"
    assert categorise(False, "abstained", "no_claims") == "retrieval_miss_abstained"
    assert categorise(False, "incorrect", "fully_supported") == "retrieval_miss_incorrect"
    assert categorise(False, "error", "no_claims") == "pipeline_error"


def test_check_runs_allows_only_pipeline_and_k_to_vary():
    base = {"corpus_version": "v1", "model_name": "m", "temperature": 0.0, "prompt_version": "p",
            "retriever": "hybrid"}
    varied = check_runs([{**base, "pipeline": "v1", "top_k": 5}, {**base, "pipeline": "v2", "top_k": 5}])
    assert varied == {"pipeline": ["v1", "v2"], "top_k": [5, 5]}
    with pytest.raises(ValueError, match="retriever"):
        check_runs([base, {**base, "retriever": "bm25"}])


def test_score_run_uses_annotation_labels_and_checks_v2_stats():
    record = {"question_id": "q1", "status": "success", "answer": "France won [a_1].",
              "retrieved_passages": passages("a_1", "b_1", "c_1"), "decomposition": {"status": "success"},
              "evidence_stats": {"n_queries": 2, "n_retrieved": 6, "n_unique": 3, "n_merged": 3}}
    annotation = {"items": [{"question_id": "q1", "answer": record["answer"], "answer_label": "correct",
                             "claims": [{"claim": "France won.", "citations": ["a_1"], "support": {"a_1": 2}}]}]}
    manifest = {"pipeline": "v2", "top_k": 5}
    [row] = score_run({"q1": Q}, [record], annotation, manifest, [5, 10])
    assert row["category"] == "success" and row["all_gold_passages"] == 1.0
    assert row["duplicates_removed"] == 3 and row["n_evidence"] == 3
    record["evidence_stats"]["n_merged"] = 4
    with pytest.raises(ValueError, match="n_merged"):
        score_run({"q1": Q}, [record], annotation, manifest, [5])
    v1 = {**record, "retrieved_passages": passages("a_1", "b_1", "c_1", "d_1", "e_1", "f_1")}
    del v1["evidence_stats"]
    with pytest.raises(ValueError, match="top_k"):
        score_run({"q1": Q}, [v1], annotation, {"pipeline": "v1", "top_k": 5}, [5])


def test_repeats_use_labels_by_exact_answer_text(tmp_path, monkeypatch):
    import json
    import scripts.evaluate_v2 as ev

    monkeypatch.setattr(ev, "PROJECT_ROOT", tmp_path)

    def run(name, answer, top_k=5):
        directory = tmp_path / name
        directory.mkdir()
        manifest = {"run_id": name, "pipeline": "v1", "top_k": top_k, "retriever": "hybrid", "model_name": "m"}
        (directory / "run_manifest.json").write_text(json.dumps(manifest))
        record = {"question_id": "q1", "status": "success", "answer": answer,
                  "retrieved_passages": passages("a_1", "b_1")}
        (directory / "predictions.jsonl").write_text(json.dumps(record) + "\n")
        return name

    frozen, repeat = run("r1", "France [a_1]."), run("r2", "Cannot be determined from the given evidence.")
    (tmp_path / "cit.json").write_text(json.dumps({"run_id": "r1", "items": [
        {"question_id": "q1", "answer": "France [a_1].", "answer_label": "correct", "claims": []}]}))
    (tmp_path / "rep.json").write_text(json.dumps({"review_status": "draft", "items": [
        {"run_id": "r2", "question_id": "q1", "answer": "Cannot be determined from the given evidence.",
         "answer_label": "abstained"}]}))
    config = {"retrieval_cutoffs": [5],
              "prediction_runs": [{"label": "v1_k5", "predictions": frozen, "citations": "cit.json"}],
              "repeats": {"answer_labels": "rep.json", "runs": {"v1_k5": [repeat]}}}
    summary = ev.summarise_repeats(config, {"q1": Q})
    item = summary["configs"]["v1_k5"]
    assert item["correct"]["values"] == [1, 0] and item["abstained"]["values"] == [0, 1]
    assert item["unstable_questions"] == ["q1"]
    run("r3", "Spain [a_1].", top_k=10)
    config["repeats"]["runs"]["v1_k5"] = ["r3"]
    with pytest.raises(ValueError, match="no answer label"):
        ev.summarise_repeats(config, {"q1": Q})


def test_evidence_scores_use_fact_groups_when_resolved():
    question = {**Q, "gold_passage_groups": [["a_chunk_1", "a_chunk_9"], ["b_chunk_1", "c_chunk_4"]]}
    row = evidence_scores(question, passages("a_chunk_9", "c_chunk_4"), [1, 2], depth=5)
    assert row["all_gold_passages"] == 1.0 and row["gold_passage_coverage"] == 1.0
    assert row["all_gold_passages@1"] == 0.0 and row["all_gold_passages@2"] == 1.0
    assert row["all_gold_documents"] == 1.0  # documents of a fact's group are alternatives too
    partial = evidence_scores(question, passages("x_chunk_1", "a_chunk_1"), [5], depth=5)
    assert partial["gold_passage_coverage"] == 0.5 and partial["all_gold_passages"] == 0.0
