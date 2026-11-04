import copy
import json
from pathlib import Path

import pytest
import yaml

from scripts.evaluate import main, score_records, score_run, validate_compatible_runs
from src.evaluation.answer_metrics import ABSTENTION, exact_match, score_answer, token_f1
from src.evaluation.error_analysis import retrieval_hit
from src.evaluation.retrieval_metrics import all_support_recall, mrr, ndcg_at_k, precision_at_k, recall_at_k
from src.utils.io_utils import sha256_file
from src.utils.text_utils import normalise_answer, tokenise


def question(qid="q1"):
    return {"id": qid, "question": "Who won?", "question_type": "champion",
            "gold_answer": "Uruguay", "accepted_answers": ["URU"],
            "gold_passages": ["gold"], "gold_documents": ["d1"],
            "acceptable_passages": ["gold", "alternative"]}


def prediction(qid="q1", status="success"):
    return {"question_id": qid, "answer": "Uruguay [alternative]", "status": status,
            "citations": ["alternative"],
            "retrieved_passages": [{"chunk_id": "alternative", "doc_id": "d2"}]}


@pytest.mark.parametrize("retrieved,gold,k,hit,all_hit", [
    ([], ["gold"], 5, 0, 0),
    (["gold"], [], 5, 0, 0),
    (["x", "gold"], ["gold"], 1, 0, 0),
    (["x", "gold"], ["gold"], 2, 1, 1),
    (["gold"], ["gold", "other"], 1, 1, 0),
    (["gold"], ["gold", "gold"], 1, 1, 1),
])
def test_retrieval_cases(retrieved, gold, k, hit, all_hit):
    assert recall_at_k(retrieved, gold, k) == hit
    assert all_support_recall(retrieved, gold, k) == all_hit


@pytest.mark.parametrize("k", [0, -1, True, 1.5])
def test_invalid_cutoff(k):
    with pytest.raises(ValueError):
        recall_at_k([], [], k)


def test_rank_and_optional_metrics():
    assert mrr(["wrong", "gold"], ["gold"]) == 0.5
    assert mrr([], ["gold"]) == 0
    assert precision_at_k(["gold"], ["gold"], 2) == 0.5
    assert ndcg_at_k(["gold", "other"], ["gold", "other"], 2) == 1
    assert ndcg_at_k(["gold", "gold"], ["gold", "other"], 2) < 1


def test_answer_normalization_and_bm25_unchanged():
    assert normalise_answer(" The Estadio Centenario! ") == "estadio centenario"
    assert normalise_answer("3–3") == normalise_answer("3-3")
    assert tokenise("World_Cup 2022") == ["world", "cup", "2022"]


def test_answer_scores():
    assert exact_match("The Uruguay!", "Uruguay") == 1
    assert score_answer("URU [alternative]", "Uruguay", ["URU"])["em"] == 1
    assert token_f1("goal goal win", "goal win win") == pytest.approx(2 / 3)
    assert token_f1("", "Uruguay") == 0
    assert token_f1("", "") == 1
    assert score_answer("Uruguay won the tournament.", "Uruguay")["em"] == 0


@pytest.mark.parametrize("answer,status", [
    (ABSTENTION, "success"), ("Uruguay", "error"), ("", "success"), ("Uruguay", "missing"),
])
def test_non_answers_score_zero(answer, status):
    assert score_answer(answer, "Uruguay", status=status) == {"em": 0, "token_f1": 0}


def test_v1_relevance_matches_member_b():
    record, q = prediction(), question()
    report = score_records([q], [record], [1, 3, 10], 1)
    assert report["overall"]["recall@1"]["value"] == float(retrieval_hit(record, q)) == 1
    assert report["overall"]["all_gold_passages@1"]["value"] == 0
    assert report["overall"]["recall@10"] == {"value": None, "n": 0}


def test_missing_error_and_abstention_denominator():
    records = [prediction(), prediction("q2", "error"), prediction("q3")]
    records[-1]["answer"] = ABSTENTION
    report = score_records([question(f"q{i}") for i in range(1, 5)], records, [1], 1)
    assert report["overall"]["em"] == {"value": 0.25, "n": 4}
    assert report["counts"] == {"success": 2, "error": 1, "missing": 1, "abstained": 1}


def test_document_cutoff_means_first_k_passages():
    record = prediction()
    record["retrieved_passages"] = [
        {"chunk_id": "x", "doc_id": "d2"}, {"chunk_id": "y", "doc_id": "d2"},
        {"chunk_id": "gold", "doc_id": "d1"},
    ]
    report = score_records([question()], [record], [1, 2, 3], 3)
    assert report["overall"]["all_gold_documents@2"]["value"] == 0
    assert report["overall"]["all_gold_documents@3"]["value"] == 1


@pytest.mark.parametrize("kind", ["duplicate", "unknown", "dry_run", "duplicate_chunk"])
def test_invalid_predictions(kind):
    records = [prediction()]
    if kind == "duplicate":
        records.append(prediction())
    elif kind == "unknown":
        records[0]["question_id"] = "unknown"
    elif kind == "dry_run":
        records[0]["status"] = "dry_run"
    else:
        records[0]["retrieved_passages"] *= 2
    with pytest.raises(ValueError):
        score_records([question()], records, [1], 5)


def write_fixture(root):
    benchmark = root / "questions.json"
    benchmark.write_text(json.dumps([question()]), encoding="utf-8")
    runs = []
    for method in ("bm25", "dense"):
        directory = root / method
        directory.mkdir()
        source = directory / "predictions.jsonl"
        record = prediction()
        source.write_text(json.dumps(record) + "\n", encoding="utf-8")
        manifest = {
            "run_id": method, "corpus_version": "v1", "corpus_sha256": "same-corpus",
            "benchmark_version": "v1", "benchmark_file_sha256": sha256_file(benchmark),
            "retriever": method, "top_k": 5, "model_name": "deepseek-v4-flash",
            "temperature": 0.0, "seed": None, "prompt_version": "rag-v1-001", "pipeline": "v1",
        }
        (directory / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        annotation = root / f"{method}-citations.json"
        annotation.write_text(json.dumps({
            "run_id": method, "benchmark_file_sha256": sha256_file(benchmark),
            "predictions_sha256": sha256_file(source), "review_status": "draft",
            "items": [{"question_id": "q1", "answer": record["answer"], "answer_label": "correct",
                       "claims": [{"claim": "Uruguay won.", "citations": ["alternative"],
                                   "support": {"alternative": 2}}]}],
        }), encoding="utf-8")
        runs.append({"retriever": method, "predictions": str(directory), "citations": str(annotation)})
    return {
        "corpus_version": "v1", "benchmark": str(benchmark),
        "benchmark_file_sha256": sha256_file(benchmark), "relevance": "acceptable_passages",
        "answer_normalization": "lowercase, strip punctuation and articles, collapse whitespace",
        "retrieval_cutoffs": [1, 3, 5, 10], "prediction_runs": runs,
    }


def test_cli_writes_reports_without_any_api(tmp_path):
    config = write_fixture(tmp_path)
    path = tmp_path / "eval.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    output = tmp_path / "results"
    assert main(["--config", str(path), "--out", str(output)]) == 0
    result_path = next(output.glob("*/metrics.json"))
    result = json.loads(result_path.read_text(encoding="utf-8"))
    assert len(result["reports"]) == 2
    for report in result["reports"]:
        assert report["overall"]["em"]["value"] == 1
        assert report["overall"]["recall@10"]["value"] is None
        assert report["citations"]["provisional"]
        assert report["citations"]["precision_strict"] == 1
    assert (result_path.parent / "report.md").is_file()


def test_frozen_prediction_hash_is_enforced(tmp_path):
    config = write_fixture(tmp_path)
    run = config["prediction_runs"][0]
    path = Path(run["predictions"]) / "predictions.jsonl"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="changed since annotation"):
        score_run(config, [question()], run, config["benchmark_file_sha256"])


@pytest.mark.parametrize("field", ["corpus_sha256", "model_name", "temperature", "prompt_version"])
def test_controlled_run_mismatch(tmp_path, field):
    config = write_fixture(tmp_path)
    directories = [run["predictions"] for run in config["prediction_runs"]]
    path = Path(directories[1]) / "run_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest[field] = "different"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="Cannot compare runs"):
        validate_compatible_runs(directories)


def test_missing_inputs_explained(tmp_path, capsys):
    config = write_fixture(tmp_path)
    config["prediction_runs"][0]["predictions"] = str(tmp_path / "not_received")
    path = tmp_path / "eval.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    assert main(["--config", str(path), "--check-inputs"]) == 1
    assert "Ask B" in capsys.readouterr().out