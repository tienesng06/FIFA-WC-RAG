from scripts.evaluate_retrieval import score_question


def test_score_question_groups():
    ranked = ["x", "a2", "y", "z", "w", "b1"] + [f"n{i}" for i in range(14)]
    row = score_question(ranked, [["a1", "a2"], ["b1"]])
    assert row["recall@1"] == 0.0 and row["recall@3"] == 1.0
    assert row["all_support@5"] == 0.0 and row["all_support@10"] == 1.0
    assert row["mrr"] == 0.5


def test_score_question_miss():
    row = score_question(["x"] * 20, [["a"]])
    assert row["recall@20"] == 0.0 and row["mrr"] == 0.0
