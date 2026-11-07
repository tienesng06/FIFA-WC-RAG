"""Validate benchmark annotations against one corpus release."""
import argparse
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.io_utils import corpus_paths


def _corpus_records(version: str) -> tuple[set[str], set[str], dict[str, str]]:
    chunks_path = corpus_paths(version)["chunks"]
    chunks = [json.loads(line) for line in chunks_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    chunk_ids = {item.get("chunk_id") for item in chunks}
    doc_ids = {item.get("doc_id") for item in chunks}
    texts: dict[str, list[str]] = {}
    for item in chunks:
        texts.setdefault(item["doc_id"], []).append(item.get("text", ""))
    return chunk_ids, doc_ids, {doc_id: "\n".join(parts) for doc_id, parts in texts.items()}


def validate_benchmark(benchmark: str | Path, corpus_version: str) -> list[dict]:
    benchmark = Path(benchmark)
    question_file = benchmark if benchmark.is_file() else benchmark / "questions.json"
    questions = json.loads(question_file.read_text(encoding="utf-8"))
    chunk_ids, doc_ids, document_text = _corpus_records(corpus_version)
    errors: list[dict] = []
    seen_question_ids: set[str] = set()
    for index, question in enumerate(questions):
        label = question.get("id", f"row {index + 1}")
        if label in seen_question_ids:
            errors.append({"benchmark": str(benchmark), "id": label, "error": "duplicate question id"})
        seen_question_ids.add(label)
        for singular, plural in (("gold_passage", "gold_passages"), ("gold_document", "gold_documents")):
            if singular in question or plural not in question:
                errors.append({"benchmark": str(benchmark), "id": label, "error": f"schema must use {plural}"})
        passages = question.get("gold_passages", [])
        documents = question.get("gold_documents", [])
        for values, kind, existing in ((passages, "chunk_id", chunk_ids), (documents, "doc_id", doc_ids)):
            if not isinstance(values, list):
                errors.append({"benchmark": str(benchmark), "id": label, "error": f"{kind} field must be an array"})
                continue
            if len(values) != len(set(values)):
                errors.append({"benchmark": str(benchmark), "id": label, "error": f"duplicate {kind} in annotation"})
            for value in values:
                if value not in existing:
                    errors.append({"benchmark": str(benchmark), "id": label, "error": f"unknown {kind}: {value}"})
        acceptable = question.get("acceptable_passages")
        if acceptable is not None:
            if not isinstance(acceptable, list):
                errors.append({"benchmark": str(benchmark), "id": label, "error": "acceptable_passages must be an array"})
            else:
                if len(acceptable) != len(set(acceptable)):
                    errors.append({"benchmark": str(benchmark), "id": label, "error": "duplicate chunk_id in acceptable_passages"})
                for value in acceptable:
                    if value not in chunk_ids:
                        errors.append({"benchmark": str(benchmark), "id": label, "error": f"unknown acceptable chunk_id: {value}"})
                if isinstance(passages, list) and not set(passages) <= set(acceptable):
                    errors.append({"benchmark": str(benchmark), "id": label, "error": "acceptable_passages must include every gold passage"})
        hops = question.get("num_hops")
        if type(hops) is not int or hops < 1:
            errors.append({"benchmark": str(benchmark), "id": label, "error": "num_hops must be an int >= 1"})
        for evidence in question.get("gold_evidence", []) or []:
            doc_id = evidence.get("doc_id")
            quote = " ".join(evidence.get("quote", "").split()).casefold()
            text = " ".join(document_text.get(doc_id, "").split()).casefold()
            if not quote or quote not in text:
                errors.append({"benchmark": str(benchmark), "id": label, "error": f"gold_evidence quote not found in {doc_id}"})
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", nargs="+", required=True)
    parser.add_argument("--corpus-version", default="v1")
    args = parser.parse_args()
    errors = [error for path in args.benchmark for error in validate_benchmark(path, args.corpus_version)]
    print(f"{'BENCHMARK':32} {'QUESTION':16} ERROR")
    print("-" * 100)
    if errors:
        for error in errors:
            print(f"{error['benchmark']:32} {error['id']:16} {error['error']}")
    else:
        for path in args.benchmark:
            print(f"{path:32} {'—':16} PASS")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
