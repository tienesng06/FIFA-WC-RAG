import json

import yaml

from scripts import evaluate_synthetic as es


def test_wilson_and_mcnemar():
    lo, hi = es.wilson(8, 10)
    assert round(lo, 3) == 0.490 and round(hi, 3) == 0.943
    assert es.mcnemar_exact(0, 0) == 1.0
    assert round(es.mcnemar_exact(6, 1), 3) == 0.125
    assert round(es.mcnemar_exact(11, 2), 4) == 0.0225


def _run(root, name, corpus, answers, sha):
    run = root / "outputs" / "predictions" / name
    run.mkdir(parents=True)
    meta = {"benchmark_path": "bench/questions.json", "benchmark_sha256": sha, "pipeline": "v1",
            "retriever": "hybrid", "top_k": 5, "corpus_version": corpus, "model_name": "m",
            "temperature": 0.0, "prompt_version": "p"}
    lines = [json.dumps({"question_id": qid, "answer": ans, "status": "success", "run_metadata": meta,
                         "retrieved_passages": [{"chunk_id": "c1", "doc_id": "d"}]}) for qid, ans in answers.items()]
    (run / "predictions.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_score_end_to_end(monkeypatch, tmp_path):
    import hashlib
    questions = [
        {"id": "q1", "composition": "single", "stratum": "both", "question_type": "champion",
         "answer_parts": [["Brazil"]], "exclude": []},
        {"id": "q2", "composition": "single", "stratum": "both", "question_type": "champion",
         "answer_parts": [["Italy"]], "exclude": []},
        {"id": "q3", "composition": "multi_fact", "stratum": "both", "question_type": "multi_fact",
         "answer_parts": [["Spain"], ["1–0", "0–1"]], "exclude": []},
    ]
    (tmp_path / "bench").mkdir()
    bench = tmp_path / "bench" / "questions.json"
    bench.write_text(json.dumps(questions), encoding="utf-8")
    sha = hashlib.sha256(bench.read_bytes()).hexdigest()
    for corpus in ("v1", "v1.1"):
        gold = tmp_path / "gold" / corpus
        gold.mkdir(parents=True)
        (gold / "questions.json").write_text(json.dumps(
            [{"id": q["id"], "gold_passage_groups": [["c1"]] * len(q["answer_parts"])} for q in questions]))
    _run(tmp_path, "r1", "v1", {"q1": "Brazil", "q2": "France", "q3": "Spain won."}, sha)
    _run(tmp_path, "r2", "v1.1", {"q1": "Brazil", "q2": "Italy", "q3": "Spain won 1-0."}, sha)
    monkeypatch.setattr(es, "PROJECT_ROOT", tmp_path)
    config = yaml.safe_load("""
benchmark: bench/questions.json
resolved_gold: "gold/{corpus}/questions.json"
output_dir: out
configurations:
  A: {key: "v1|hybrid|k5|v1"}
  B: {key: "v1|hybrid|k5|v1.1"}
comparisons:
  - {name: corpus, role: primary, family: primary, a: A, b: B, cells: [single/both, composite/both]}
  - {name: gradient, family: gradient, test: fisher, config: B, cells: [single/both, multi_fact/both]}
""")
    metrics, rows = es.score(config)
    a, b = metrics["configurations"]["A"]["cells"], metrics["configurations"]["B"]["cells"]
    assert a["single/both"]["accuracy_mean"] == 0.5 and b["single/both"]["accuracy_mean"] == 1.0
    assert a["composite/both"]["partial_mean"] == 1.0 and b["composite/both"]["majority_correct"] == 1
    assert a["single/both"]["all_facts"] == 1.0
    single = metrics["comparisons"][0]
    assert (single["b_correct_a_not"], single["a_correct_b_not"]) == (1, 0)
    assert b["multi_fact/both"]["n"] == 1  # per-composition cells exist alongside single/composite
    fisher = metrics["comparisons"][-1]
    assert (fisher["accuracy_a"], fisher["accuracy_b"], fisher["p_exact_mcnemar"]) == (1.0, 1.0, 1.0)
    assert len(rows) == 6
    assert "Synthetic benchmark results" in es.report(metrics)
