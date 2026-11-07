"""Resolve benchmark quotes to passages in a different corpus release."""
import argparse
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.io_utils import corpus_paths


def resolve_gold(benchmark: str | Path, corpus_version: str, out: str | Path) -> tuple[Path, list[str]]:
    benchmark = Path(benchmark)
    source = benchmark if benchmark.is_file() else benchmark / "questions.json"
    questions = json.loads(source.read_text(encoding="utf-8"))
    chunks = [json.loads(line) for line in corpus_paths(corpus_version)["chunks"].read_text(encoding="utf-8").splitlines() if line.strip()]
    unresolved: list[str] = []
    resolved_questions = []
    for question in questions:
        item = dict(question)
        matched_ids: list[str] = []
        for evidence in question.get("gold_evidence", []) or []:
            quote = " ".join(evidence.get("quote", "").split()).casefold()
            doc_id = evidence.get("doc_id")
            matches = [chunk for chunk in chunks if (not doc_id or chunk.get("doc_id") == doc_id)
                       and quote and quote in " ".join(chunk.get("text", "").split()).casefold()]
            tag = f"{question.get('id', '?')} quote={evidence.get('quote', '')!r}"
            if not matches:
                unresolved.append(f"UNRESOLVED {tag}")
            elif len(matches) > 1:
                unresolved.append(f"AMBIGUOUS {tag}: {', '.join(chunk['chunk_id'] for chunk in matches)}")
                matched_ids.extend(chunk["chunk_id"] for chunk in matches)
            else:
                matched_ids.append(matches[0]["chunk_id"])
        if question.get("gold_evidence"):
            item["gold_passages"] = list(dict.fromkeys(matched_ids))
        resolved_questions.append(item)
    output_dir = Path(out)
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / "questions.json"
    output.write_text(json.dumps(resolved_questions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output, unresolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", required=True)
    parser.add_argument("--corpus-version", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    output, unresolved = resolve_gold(args.benchmark, args.corpus_version, args.out)
    print(f"Resolved annotations: {output}")
    for line in unresolved:
        print(line)
    return 1 if unresolved else 0


if __name__ == "__main__":
    raise SystemExit(main())
