"""Create human-review proposals for optional V1 gold evidence annotations."""
import json
import re
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.io_utils import corpus_paths


def seed_gold_evidence(benchmark: str | Path = "benchmark/v1/questions.json", out: str | Path = "benchmark/proposals/gold_evidence_v1.json") -> Path:
    source = Path(benchmark)
    questions = json.loads(source.read_text(encoding="utf-8"))
    chunks = [json.loads(line) for line in corpus_paths("v1")["chunks"].read_text(encoding="utf-8").splitlines() if line.strip()]
    by_id = {chunk["chunk_id"]: chunk for chunk in chunks}
    proposals = []
    for question in questions:
        answer = str(question.get("gold_answer", "")).strip().casefold()
        candidates = []
        for chunk_id in question.get("gold_passages", []):
            chunk = by_id.get(chunk_id)
            if not chunk:
                continue
            sentences = [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", chunk.get("text", "")) if sentence.strip()]
            for sentence in sentences:
                if answer and answer in sentence.casefold():
                    candidates.append((len(sentence), sentence, chunk))
        review_reason = None
        if candidates:
            _, quote, chunk = min(candidates, key=lambda value: value[0])
        else:
            chunk = next((by_id[cid] for cid in question.get("gold_passages", []) if cid in by_id), None)
            quote = ""
            if chunk:
                sentences = [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", chunk.get("text", "")) if sentence.strip()]
                quote = sentences[0] if sentences else chunk.get("text", "").strip()
            review_reason = "No sentence containing gold_answer was found; verify or replace proposal."
        evidence = []
        if chunk and quote:
            evidence.append({
                "doc_id": chunk["doc_id"],
                "section": chunk.get("section", ""),
                "quote": quote,
                "corpus_version": "v1",
            })
        proposals.append({
            "question_id": question.get("id"),
            "gold_answer": question.get("gold_answer"),
            "proposed_gold_evidence": evidence,
            "review_reason": review_reason,
        })
    output = Path(out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(proposals, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", default="benchmark/v1/questions.json")
    parser.add_argument("--out", default="benchmark/proposals/gold_evidence_v1.json")
    args = parser.parse_args()
    print(seed_gold_evidence(args.benchmark, args.out))


if __name__ == "__main__":
    main()
