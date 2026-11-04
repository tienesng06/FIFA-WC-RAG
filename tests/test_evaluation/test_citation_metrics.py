"""Unit tests for claim-level citation metrics and annotator agreement."""

import json
from pathlib import Path

import pytest

from src.evaluation.citation_metrics import (
    annotation_agreement, citation_precision, citation_recall, citation_report,
    cohen_kappa, question_citation_scores, validate_annotations,
)


def claim(*support, text="A fact."):
    return {"claim": text, "citations": [c for c, _ in support], "support": dict(support)}


def item(qid, claims, label="correct", answer="x"):
    return {"question_id": qid, "answer": answer, "answer_label": label, "claims": claims}


def prediction(qid, answer="x", citations=()):
    return {"question_id": qid, "answer": answer, "citations": list(citations)}


def test_perfect_citations():
    items = [item("q1", [claim(("c1", 2)), claim(("c1", 2), ("c2", 2))])]
    assert citation_precision([], items) == 1.0
    assert citation_recall([], items) == 1.0
    assert question_citation_scores(items[0])["label"] == "fully_supported"


def test_partial_support_counts_only_when_lenient():
    items = [item("q1", [claim(("c1", 1)), claim(("c2", 2))])]
    assert citation_precision([], items) == 0.5
    assert citation_recall([], items) == 0.5
    assert citation_precision([], items, threshold=1) == 1.0
    assert citation_recall([], items, threshold=1) == 1.0
    assert question_citation_scores(items[0])["label"] == "partially_supported"


def test_uncited_claim_lowers_recall_not_precision():
    items = [item("q1", [claim(("c1", 2)), claim()])]
    assert citation_precision([], items) == 1.0
    assert citation_recall([], items) == 0.5
    assert question_citation_scores(item("q2", [claim()]))["label"] == "uncited"


def test_duplicate_citation_of_one_claim_is_counted_per_pair():
    # A claim covered by one good and one unsupported citation: recall 1, precision 1/2.
    items = [item("q1", [claim(("c1", 2), ("c9", 0))])]
    assert citation_recall([], items) == 1.0
    assert citation_precision([], items) == 0.5


def test_unsupported_answer():
    items = [item("q1", [claim(("c1", 0))], label="incorrect")]
    assert citation_precision([], items) == 0.0
    assert question_citation_scores(items[0])["label"] == "unsupported"


def test_abstentions_and_empty_inputs_are_undefined_not_zero():
    items = [item("q1", [], label="abstained")]
    assert citation_precision([], items) is None
    assert citation_recall([], items) is None
    assert citation_precision([], []) is None
    report = citation_report([], items)
    assert report["n_items"] == 1 and report["n_items_with_claims"] == 0
    assert report["answer_labels"] == {"abstained": 1}


def test_predictions_restrict_scored_items():
    items = [item("q1", [claim(("c1", 2))]), item("q2", [claim(("c1", 0))])]
    assert citation_precision([prediction("q1")], items) == 1.0
    assert citation_precision([], items) == 0.5


def test_report_has_strict_lenient_and_macro():
    items = [item("q1", [claim(("c1", 2))]), item("q2", [claim(("c1", 1)), claim(("c2", 2))])]
    report = citation_report([], items)
    assert report["precision_strict"] == pytest.approx(2 / 3)
    assert report["precision_lenient"] == 1.0
    assert report["precision_strict_macro"] == pytest.approx((1 + 0.5) / 2)


def test_validation_catches_schema_and_prediction_mismatches():
    bad = [
        item("q1", [{"claim": "x", "citations": ["c1"], "support": {"c2": 2}}]),
        item("q2", [claim(("c1", 3))], label="maybe"),
        item("q3", [claim(("c1", 2))], label="abstained"),
        item("q3", []),
    ]
    errors = validate_annotations(bad)
    assert any("support keys" in e for e in errors)
    assert any("0, 1, or 2" in e for e in errors)
    assert any("unknown answer_label" in e for e in errors)
    assert any("must not have claims" in e for e in errors)
    assert any("duplicate item" in e for e in errors)

    good = [item("q1", [claim(("c1", 2))], answer="A [c1].")]
    assert validate_annotations(good, [prediction("q1", "A [c1].", ["c1"])]) == []
    errors = validate_annotations(good, [prediction("q1", "B", ["c2"]), prediction("q2")])
    assert any("answer text differs" in e for e in errors)
    assert any("not cited by the prediction" in e for e in errors)
    assert any("q2: prediction has no annotation item" in e for e in errors)


def test_cohen_kappa():
    assert cohen_kappa([2, 2, 0, 0], [2, 2, 0, 0]) == 1.0
    assert cohen_kappa([2, 0], [0, 2]) == pytest.approx(-1.0)
    assert cohen_kappa([2, 2], [2, 2]) == 1.0
    assert cohen_kappa([], []) is None


def test_annotation_agreement_reports_disagreements_and_segmentation():
    first = [item("q1", [claim(("c1", 2))]), item("q2", [claim(("c1", 2))]), item("q3", [claim(("c1", 2))])]
    second = [item("q1", [claim(("c1", 1))]), item("q2", [claim(("c1", 2))], label="partial"),
              item("q3", [claim(("c1", 2)), claim(("c1", 2))])]
    result = annotation_agreement(first, second)
    assert result["shared_questions"] == 3
    assert result["segmentation_disagreements"] == ["q3"]
    assert result["support_pairs_compared"] == 2
    assert result["support_agreement"] == 0.5
    assert result["answer_label_agreement"] == pytest.approx(2 / 3)
    fields = {(d["question_id"], d["field"]) for d in result["disagreements"]}
    assert ("q1", "claim 0 c1") in fields and ("q2", "answer_label") in fields


@pytest.mark.parametrize("path", sorted(Path("benchmark/annotations/citations/v1").glob("*.json")))
def test_committed_citation_annotations_are_valid(path):
    annotation = json.loads(path.read_text(encoding="utf-8"))
    assert validate_annotations(annotation) == []
    assert len(annotation["predictions_sha256"]) == 64
