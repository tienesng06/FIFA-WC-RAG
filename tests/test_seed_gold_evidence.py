import json

from scripts import seed_gold_evidence


def test_seed_gold_evidence_proposes_shortest_answer_sentence(monkeypatch, tmp_path):
    chunks_path = tmp_path / "chunks.jsonl"
    chunks_path.write_text(json.dumps({
        "chunk_id": "c1", "doc_id": "d1", "section": "Final", "text":
        "Argentina won the 2022 FIFA World Cup. Argentina beat France in the final.",
    }) + "\n", encoding="utf-8")
    monkeypatch.setattr(seed_gold_evidence, "corpus_paths", lambda version: {"chunks": chunks_path})
    benchmark = tmp_path / "questions.json"
    benchmark.write_text(json.dumps([{
        "id": "q1", "gold_answer": "Argentina", "gold_passages": ["c1"],
    }]), encoding="utf-8")
    output = seed_gold_evidence.seed_gold_evidence(benchmark, tmp_path / "proposal.json")
    proposal = json.loads(output.read_text(encoding="utf-8"))[0]
    assert proposal["proposed_gold_evidence"][0]["quote"] == "Argentina beat France in the final."
    assert "gold_evidence" not in json.loads(benchmark.read_text(encoding="utf-8"))[0]
