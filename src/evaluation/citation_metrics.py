"""
citation_metrics.py — Phase 5.3.
Evaluates citation quality from claim-level annotations:
  - Citation Precision  (does the cited passage support the claim?)
  - Citation Recall     (are all claims supported by citations?)

Annotation scale (per claim × cited passage):
    0 = citation does not support the claim
    1 = partially supports
    2 = fully supports

Annotation format and rules: benchmark/annotations/CITATION_GUIDE.md.
A pair counts as correct when its label is >= ``threshold`` (2 = strict,
1 = lenient). Abstentions, pipeline errors, and answers without factual claims
contribute no claims or pairs; they are counted separately, never as 0 or 1.
"""
from collections import Counter
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

SUPPORT_LABELS = (0, 1, 2)
ANSWER_LABELS = ("correct", "partial", "incorrect", "abstained", "error")
NO_CLAIM_LABELS = ("abstained", "error")


def load_citation_annotations(path: str | Path) -> Dict[str, Any]:
    with Path(path).open(encoding="utf-8") as file:
        return json.load(file)


def _items(annotations: Dict[str, Any] | List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return annotations["items"] if isinstance(annotations, dict) else annotations


def _by_id(predictions: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    return {record["question_id"]: record for record in predictions}


def validate_annotations(
    annotations: Dict[str, Any] | List[Dict[str, Any]],
    predictions: Optional[List[Dict[str, Any]]] = None,
) -> List[str]:
    """Return human-readable problems; an empty list means the file is usable.

    With ``predictions``, also check that each item matches the frozen
    prediction it annotates (same answer text, citations that were output).
    """
    errors: List[str] = []
    records = _by_id(predictions) if predictions is not None else {}
    seen: set[str] = set()
    for item in _items(annotations):
        qid = item.get("question_id", "?")
        if qid in seen:
            errors.append(f"{qid}: duplicate item")
        seen.add(qid)
        label = item.get("answer_label")
        if label not in ANSWER_LABELS:
            errors.append(f"{qid}: unknown answer_label {label!r}")
        claims = item.get("claims")
        if not isinstance(claims, list):
            errors.append(f"{qid}: claims must be an array")
            continue
        if label in NO_CLAIM_LABELS and claims:
            errors.append(f"{qid}: {label} items must not have claims")
        for index, claim in enumerate(claims):
            where = f"{qid} claim {index}"
            if not str(claim.get("claim", "")).strip():
                errors.append(f"{where}: empty claim text")
            cited = claim.get("citations")
            support = claim.get("support")
            if not isinstance(cited, list) or not isinstance(support, dict):
                errors.append(f"{where}: citations must be an array and support an object")
                continue
            if len(cited) != len(set(cited)):
                errors.append(f"{where}: duplicate citation")
            if set(cited) != set(support):
                errors.append(f"{where}: support keys must equal citations")
            for chunk_id, value in support.items():
                if value not in SUPPORT_LABELS:
                    errors.append(f"{where}: support for {chunk_id} must be 0, 1, or 2")
        if predictions is None:
            continue
        record = records.get(qid)
        if record is None:
            errors.append(f"{qid}: no prediction with this question_id")
            continue
        if item.get("answer") != record.get("answer"):
            errors.append(f"{qid}: answer text differs from the prediction")
        output = set(record.get("citations") or [])
        for claim in claims:
            for chunk_id in claim.get("citations") or []:
                if chunk_id not in output:
                    errors.append(f"{qid}: {chunk_id} was not cited by the prediction")
    if predictions is not None:
        for qid in records:
            if qid not in seen:
                errors.append(f"{qid}: prediction has no annotation item")
    return errors


def question_citation_scores(item: Dict[str, Any], threshold: int = 2) -> Dict[str, Any]:
    """Counts, precision/recall (None when undefined), and a summary label."""
    claims = item.get("claims") or []
    pairs = [value for claim in claims for value in (claim.get("support") or {}).values()]
    covered = sum(
        1 for claim in claims
        if any(value >= threshold for value in (claim.get("support") or {}).values())
    )
    supported_pairs = sum(1 for value in pairs if value >= threshold)
    uncited = sum(1 for claim in claims if not claim.get("citations"))
    if not claims:
        label = "no_claims"
    elif not pairs:
        label = "uncited"
    elif covered == len(claims) and supported_pairs == len(pairs):
        label = "fully_supported"
    elif any(value >= 1 for value in pairs):
        label = "partially_supported"
    else:
        label = "unsupported"
    return {
        "n_claims": len(claims),
        "n_pairs": len(pairs),
        "supported_pairs": supported_pairs,
        "covered_claims": covered,
        "uncited_claims": uncited,
        "precision": supported_pairs / len(pairs) if pairs else None,
        "recall": covered / len(claims) if claims else None,
        "label": label,
    }


def _aligned(predictions: List[Dict[str, Any]], annotations) -> List[Dict[str, Any]]:
    wanted = set(_by_id(predictions)) if predictions else None
    return [item for item in _items(annotations) if wanted is None or item["question_id"] in wanted]


def citation_precision(
    predictions: List[Dict[str, Any]],
    annotations: Dict[str, Any] | List[Dict[str, Any]],
    threshold: int = 2,
) -> Optional[float]:
    """Fraction of (claim, cited passage) pairs whose label is >= threshold.

    Micro-averaged over all pairs of the annotated predictions. Returns None
    when there are no cited pairs (e.g. every answer abstained).
    """
    scores = [question_citation_scores(item, threshold) for item in _aligned(predictions, annotations)]
    pairs = sum(score["n_pairs"] for score in scores)
    return sum(score["supported_pairs"] for score in scores) / pairs if pairs else None


def citation_recall(
    predictions: List[Dict[str, Any]],
    annotations: Dict[str, Any] | List[Dict[str, Any]],
    threshold: int = 2,
) -> Optional[float]:
    """Fraction of claims covered by at least one citation labelled >= threshold.

    Micro-averaged over all claims; uncited claims count as not covered.
    Returns None when no annotated answer makes a factual claim.
    """
    scores = [question_citation_scores(item, threshold) for item in _aligned(predictions, annotations)]
    claims = sum(score["n_claims"] for score in scores)
    return sum(score["covered_claims"] for score in scores) / claims if claims else None


def citation_report(
    predictions: List[Dict[str, Any]],
    annotations: Dict[str, Any] | List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Strict and lenient precision/recall plus the counts behind them."""
    items = _aligned(predictions, annotations)
    strict = [question_citation_scores(item, 2) for item in items]
    answered = [score for score in strict if score["n_claims"]]
    macro = lambda key: (sum(s[key] for s in answered if s[key] is not None)
                         / sum(1 for s in answered if s[key] is not None)) if answered else None
    return {
        "n_items": len(items),
        "n_items_with_claims": len(answered),
        "answer_labels": dict(Counter(item["answer_label"] for item in items)),
        "citation_labels": dict(Counter(score["label"] for score in strict)),
        "n_claims": sum(s["n_claims"] for s in strict),
        "n_pairs": sum(s["n_pairs"] for s in strict),
        "uncited_claims": sum(s["uncited_claims"] for s in strict),
        "precision_strict": citation_precision(predictions, items, 2),
        "recall_strict": citation_recall(predictions, items, 2),
        "precision_lenient": citation_precision(predictions, items, 1),
        "recall_lenient": citation_recall(predictions, items, 1),
        "precision_strict_macro": macro("precision"),
        "recall_strict_macro": macro("recall"),
    }


def cohen_kappa(first: List[Any], second: List[Any]) -> Optional[float]:
    """Cohen's kappa for two equally long label lists (None if undefined)."""
    if len(first) != len(second) or not first:
        return None
    total = len(first)
    observed = sum(a == b for a, b in zip(first, second)) / total
    counts_a, counts_b = Counter(first), Counter(second)
    expected = sum(counts_a[label] * counts_b[label] for label in counts_a) / total ** 2
    if expected == 1:
        return 1.0 if observed == 1 else None
    return (observed - expected) / (1 - expected)


def annotation_agreement(
    first: Dict[str, Any] | List[Dict[str, Any]],
    second: Dict[str, Any] | List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compare two annotators on the questions both labelled.

    Support labels are compared per (question, claim index, chunk) only where
    both annotators segmented the answer into the same number of claims; other
    questions are reported as segmentation disagreements to resolve first.
    """
    a_items = {item["question_id"]: item for item in _items(first)}
    b_items = {item["question_id"]: item for item in _items(second)}
    shared = sorted(set(a_items) & set(b_items))
    answer_a = [a_items[qid]["answer_label"] for qid in shared]
    answer_b = [b_items[qid]["answer_label"] for qid in shared]
    support_a: List[int] = []
    support_b: List[int] = []
    segmentation: List[str] = []
    disagreements: List[Dict[str, Any]] = []
    for qid in shared:
        claims_a, claims_b = a_items[qid]["claims"], b_items[qid]["claims"]
        if a_items[qid]["answer_label"] != b_items[qid]["answer_label"]:
            disagreements.append({"question_id": qid, "field": "answer_label",
                                  "first": a_items[qid]["answer_label"],
                                  "second": b_items[qid]["answer_label"]})
        if len(claims_a) != len(claims_b):
            segmentation.append(qid)
            continue
        for index, (claim_a, claim_b) in enumerate(zip(claims_a, claims_b)):
            for chunk_id in sorted(set(claim_a["support"]) & set(claim_b["support"])):
                support_a.append(claim_a["support"][chunk_id])
                support_b.append(claim_b["support"][chunk_id])
                if support_a[-1] != support_b[-1]:
                    disagreements.append({"question_id": qid, "field": f"claim {index} {chunk_id}",
                                          "first": support_a[-1], "second": support_b[-1]})
    return {
        "shared_questions": len(shared),
        "answer_label_agreement": (sum(a == b for a, b in zip(answer_a, answer_b)) / len(shared)) if shared else None,
        "answer_label_kappa": cohen_kappa(answer_a, answer_b),
        "support_pairs_compared": len(support_a),
        "support_agreement": (sum(a == b for a, b in zip(support_a, support_b)) / len(support_a)) if support_a else None,
        "support_kappa": cohen_kappa(support_a, support_b),
        "segmentation_disagreements": segmentation,
        "disagreements": disagreements,
    }
