"""
error_analysis.py — Phase 6.
Classifies incorrect examples into failure categories:
  - Retrieval errors  (passage not retrieved, lexical mismatch, chunk boundary, …)
  - Generation errors (hallucination, model ignores evidence, …)
  - Citation errors   (wrong citation, missing citation, partial support, …)

Produces the error-analysis table:
  | Retrieval | Answer | Citation | Interpretation |

Each example joins one prediction record with its benchmark question, its
claim-level citation annotation, and (optionally) a manual root-cause label
from benchmark/annotations/v1_error_analysis.json.
"""
from collections import Counter, defaultdict
from typing import List, Dict, Any, Optional

from src.evaluation.citation_metrics import question_citation_scores

# Coarse category from the three axes; manual root causes refine failures.
CATEGORY_DESCRIPTIONS = {
    "success": "Evidence retrieved, answer correct, every claim fully cited.",
    "citation_error": "Answer correct but a claim is uncited or only partly supported.",
    "retrieval_failure_abstained": "No acceptable passage retrieved; model correctly abstained.",
    "retrieval_failure_partial_answer": "No acceptable passage retrieved; model answered only part of the question.",
    "retrieval_failure_hallucination": "No acceptable passage retrieved; model gave an incorrect answer.",
    "correct_without_gold_retrieval": "No acceptable passage retrieved, yet the answer is correct.",
    "generation_failure_missed_evidence": "Acceptable passage retrieved but the model abstained.",
    "generation_failure": "Acceptable passage retrieved but the answer is incorrect or partial.",
    "pipeline_error": "The pipeline produced no valid answer (status=error).",
}

INTERPRETATION = {
    (True, "correct", "fully_supported"): "Grounded success",
    (True, "correct", "partially_supported"): "Correct; citation weaker than claim",
    (True, "correct", "uncited"): "Correct; citation missing",
    (True, "abstained", "no_claims"): "Evidence ignored (over-abstention)",
    (True, "incorrect", "unsupported"): "Generation error with unsupported citation",
    (False, "abstained", "no_claims"): "Retrieval miss handled safely",
    (False, "partial", "fully_supported"): "Retrieval miss; faithful but incomplete answer",
    (False, "incorrect", "unsupported"): "Retrieval miss leading to hallucination",
    (False, "correct", "fully_supported"): "Answer supported by a non-acceptable passage (check gold)",
}


def relevant_passages(question: Dict[str, Any]) -> List[str]:
    """V1 relevance set: any acceptable passage (falls back to gold passages)."""
    return question.get("acceptable_passages") or question.get("gold_passages") or []


def retrieval_hit(prediction: Dict[str, Any], question: Dict[str, Any]) -> bool:
    relevant = set(relevant_passages(question))
    return any(p.get("chunk_id") in relevant for p in prediction.get("retrieved_passages") or [])


def first_relevant_rank(prediction: Dict[str, Any], question: Dict[str, Any]) -> Optional[int]:
    relevant = set(relevant_passages(question))
    for rank, passage in enumerate(prediction.get("retrieved_passages") or [], start=1):
        if passage.get("chunk_id") in relevant:
            return rank
    return None


def classify_example(example: Dict[str, Any]) -> str:
    """Return the failure category for a single QA example.

    ``example`` needs ``retrieval_hit`` (bool), ``answer_label`` (see
    citation_metrics.ANSWER_LABELS), and ``citation_label`` (from
    question_citation_scores).
    """
    hit, answer, citation = example["retrieval_hit"], example["answer_label"], example["citation_label"]
    if answer == "error":
        return "pipeline_error"
    if answer == "correct":
        if citation != "fully_supported":
            return "citation_error"
        return "success" if hit else "correct_without_gold_retrieval"
    if not hit:
        return {
            "abstained": "retrieval_failure_abstained",
            "partial": "retrieval_failure_partial_answer",
        }.get(answer, "retrieval_failure_hallucination")
    return "generation_failure_missed_evidence" if answer == "abstained" else "generation_failure"


def build_examples(
    predictions: List[Dict[str, Any]],
    questions: Dict[str, Dict[str, Any]],
    citation_items: List[Dict[str, Any]],
    root_causes: Optional[Dict[tuple, Dict[str, Any]]] = None,
    run_id: str = "",
) -> List[Dict[str, Any]]:
    """Join predictions, benchmark questions, and annotations into examples.

    ``root_causes`` maps (run_id, question_id) to a manual error record.
    """
    annotations = {item["question_id"]: item for item in citation_items}
    examples = []
    for record in predictions:
        qid = record["question_id"]
        question = questions[qid]
        item = annotations.get(qid)
        if item is None:
            raise ValueError(f"{run_id}: no citation annotation for {qid}")
        scores = question_citation_scores(item, threshold=2)
        example = {
            "run_id": run_id,
            "retriever": (record.get("run_metadata") or {}).get("retriever"),
            "question_id": qid,
            "question_type": question.get("question_type"),
            "question": question.get("question"),
            "gold_answer": question.get("gold_answer"),
            "answer": record.get("answer"),
            "status": record.get("status"),
            "retrieval_hit": retrieval_hit(record, question),
            "first_relevant_rank": first_relevant_rank(record, question),
            "answer_label": "error" if record.get("status") == "error" else item["answer_label"],
            "citation_label": scores["label"],
            "citation_precision": scores["precision"],
            "citation_recall": scores["recall"],
        }
        example["category"] = classify_example(example)
        manual = (root_causes or {}).get((run_id, qid))
        if manual:
            example["root_cause"] = manual.get("root_cause")
            example["root_cause_notes"] = manual.get("notes", "")
            example["first_relevant_rank_top100"] = manual.get("first_relevant_rank_top100")
        examples.append(example)
    return examples


def build_error_table(examples: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Build the retrieval × answer × citation cross-table.

    One row per observed combination, with counts per retriever and in total.
    """
    retrievers = sorted({example.get("retriever") or "?" for example in examples})
    cells: Dict[tuple, Counter] = defaultdict(Counter)
    for example in examples:
        key = (example["retrieval_hit"], example["answer_label"], example["citation_label"])
        cells[key][example.get("retriever") or "?"] += 1
    rows = []
    for (hit, answer, citation), counts in sorted(
        cells.items(), key=lambda kv: (-sum(kv[1].values()), not kv[0][0], kv[0][1], kv[0][2])
    ):
        row = {
            "retrieval": "hit" if hit else "miss",
            "answer": answer,
            "citation": citation,
            "interpretation": INTERPRETATION.get((hit, answer, citation), "Review manually"),
        }
        row.update({retriever: counts.get(retriever, 0) for retriever in retrievers})
        row["total"] = sum(counts.values())
        rows.append(row)
    return rows


def per_category_table(examples: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Per question_type and retriever: hit rate, answer outcomes, citations."""
    groups: Dict[tuple, List[Dict[str, Any]]] = defaultdict(list)
    for example in examples:
        groups[(example["question_type"], example.get("retriever") or "?")].append(example)
    rows = []
    for (question_type, retriever), items in sorted(groups.items()):
        n = len(items)
        rows.append({
            "question_type": question_type,
            "retriever": retriever,
            "n": n,
            "retrieval_hit": sum(e["retrieval_hit"] for e in items) / n,
            "correct": sum(e["answer_label"] == "correct" for e in items) / n,
            "abstained": sum(e["answer_label"] == "abstained" for e in items) / n,
            "fully_cited": sum(e["citation_label"] == "fully_supported" for e in items) / n,
            "success": sum(e["category"] == "success" for e in items) / n,
        })
    return rows


def failures(examples: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [example for example in examples if example["category"] != "success"]


def markdown_table(rows: List[Dict[str, Any]], columns: Optional[List[str]] = None) -> str:
    if not rows:
        return "_(empty)_\n"
    columns = columns or list(rows[0])
    fmt = lambda v: f"{v:.2f}" if isinstance(v, float) else ("—" if v is None else str(v))
    lines = ["| " + " | ".join(columns) + " |", "|" + "|".join("---" for _ in columns) + "|"]
    lines += ["| " + " | ".join(fmt(row.get(c)) for c in columns) + " |" for row in rows]
    return "\n".join(lines) + "\n"
