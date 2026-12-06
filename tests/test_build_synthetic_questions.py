import hashlib
import json
from pathlib import Path

from scripts.build_synthetic_questions import build

ROOT = Path(__file__).resolve().parents[1]
FACTS = json.loads((ROOT / "benchmark/synthetic/facts.json").read_text(encoding="utf-8"))


def test_design_1_is_frozen():
    questions, _ = build(FACTS, 1)
    for q in questions:  # main() adds these two fields
        q["design_version"] = "synthetic-questions-1"
        q["facts_sha256"] = hashlib.sha256((ROOT / "benchmark/synthetic/facts.json").read_bytes()).hexdigest()
    frozen = json.loads((ROOT / "benchmark/synthetic/questions.json").read_text(encoding="utf-8"))
    assert questions == frozen


def test_multi_hop_bridges_are_unique_in_their_decade():
    facts = {fid: items[0] for fid, items in FACTS["items"].items()}
    questions, _ = build(FACTS, 2)
    hops = [q for q in questions if q["composition"] == "multi_hop"]
    assert len(hops) == 100
    for q in hops:
        f1, f2, f3 = (facts[fid] for fid in q["facts"])
        team = f1["answer_parts"][0][0]
        assert team not in {"Germany", "West Germany"}
        assert any(team in part for part in f2["answer_parts"]) and f2["year"] == f3["year"] != f1["year"]
        decade = [f for f in facts.values() if f["type"] == f2["type"] and f["year"] // 10 == f2["year"] // 10]
        assert sum(any(team in part for part in f["answer_parts"]) for f in decade) == 1, q["id"]  # y2 is unique
        assert f"of the {f2['year'] // 10 * 10}s" in q["question"]
        assert q["answer_parts"] == f3["answer_parts"]
        answers = {x.casefold() for part in f3["answer_parts"] for x in part}
        assert team.casefold() not in answers  # naming the bridge team never answers the question
