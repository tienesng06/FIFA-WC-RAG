"""Resolve benchmark quotes to passages in a different corpus release."""
import argparse
import hashlib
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


def _norm(text: str) -> str:
    return " ".join(text.split()).casefold()


def fact_groups(facts: list[dict], chunks: list[dict]) -> tuple[list[list[str]], list[str], list[str]]:
    """Chunk IDs satisfying each fact, facts with no chunk, and quotes found nowhere."""
    groups, missing, unused = [], [], []
    for fact in facts:
        group = []
        for quote in fact["quotes"]:
            needle = _norm(quote["quote"])
            hits = [chunk["chunk_id"] for chunk in chunks
                    if chunk.get("doc_id") == quote["doc_id"] and needle and needle in _norm(chunk.get("text", ""))]
            if not hits:
                unused.append(f"{quote['doc_id']}: {quote['quote']!r}")
            group.extend(hit for hit in hits if hit not in group)
        if not group:
            missing.append(fact["fact"])
        groups.append(group)
    return groups, missing, unused


def resolve_fact_evidence(benchmark: str | Path, evidence: str | Path, corpus_version: str,
                          out: str | Path) -> tuple[Path, dict]:
    """Resolve fact-level gold evidence (schema gold-evidence-2) against one corpus.

    Writes the benchmark with, per question, ``gold_passage_groups`` (one list of
    satisfying chunk IDs per needed fact; all-support = every group hit),
    ``gold_passages`` (one representative per fact) and ``acceptable_passages``
    (all satisfying chunks; any-hit relevance). The source benchmark is not changed.
    """
    benchmark = Path(benchmark)
    source = benchmark if benchmark.is_file() else benchmark / "questions.json"
    questions = json.loads(source.read_text(encoding="utf-8"))
    annotation = json.loads(Path(evidence).read_text(encoding="utf-8"))
    if annotation.get("schema_version") != "gold-evidence-2":
        raise ValueError("Evidence file must use schema gold-evidence-2")
    chunks_path = corpus_paths(corpus_version)["chunks"]
    chunks = [json.loads(line) for line in chunks_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    report = {"corpus_version": corpus_version, "benchmark": str(source), "evidence": str(evidence),
              "benchmark_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
              "evidence_sha256": hashlib.sha256(Path(evidence).read_bytes()).hexdigest(),
              "chunks_sha256": hashlib.sha256(chunks_path.read_bytes()).hexdigest(),
              "evidence_review_status": annotation.get("review_status"),
              "unresolved_facts": {}, "quotes_not_found": {}, "group_sizes": {}}
    resolved = []
    for question in questions:
        facts = annotation["items"].get(question["id"])
        if not facts:
            raise ValueError(f"{question['id']}: no gold evidence")
        groups, missing, unused = fact_groups(facts, chunks)
        if missing:
            report["unresolved_facts"][question["id"]] = missing
        if unused:
            report["quotes_not_found"][question["id"]] = unused
        report["group_sizes"][question["id"]] = [len(group) for group in groups]
        item = dict(question)
        item["gold_passage_groups"] = groups
        item["gold_passages"] = list(dict.fromkeys(group[0] for group in groups if group))
        item["acceptable_passages"] = list(dict.fromkeys(chunk_id for group in groups for chunk_id in group))
        resolved.append(item)
    output_dir = Path(out)
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / "questions.json"
    output.write_text(json.dumps(resolved, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "resolution.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", required=True)
    parser.add_argument("--corpus-version", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--evidence", help="Fact-level gold evidence (gold-evidence-2); writes passage groups.")
    args = parser.parse_args()
    if args.evidence:
        output, report = resolve_fact_evidence(args.benchmark, args.evidence, args.corpus_version, args.out)
        print(f"Resolved annotations: {output}")
        for qid, facts in report["unresolved_facts"].items():
            print(f"UNRESOLVED {qid}: {facts}")
        return 1 if report["unresolved_facts"] else 0
    output, unresolved = resolve_gold(args.benchmark, args.corpus_version, args.out)
    print(f"Resolved annotations: {output}")
    for line in unresolved:
        print(line)
    return 1 if unresolved else 0


if __name__ == "__main__":
    raise SystemExit(main())
