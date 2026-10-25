"""Check prediction run compatibility and legacy prediction inputs."""
import argparse
import json
from pathlib import Path
import sys

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.io_utils import load_json, corpus_paths


def run_manifest_for(path: str | Path) -> dict | None:
    candidate = Path(path)
    if candidate.is_dir():
        candidate = candidate / "run_manifest.json"
    if candidate.name == "run_manifest.json" and candidate.is_file():
        return load_json(str(candidate))
    return None


def validate_compatible_runs(paths: list[str | Path], allow_mismatch: bool = False) -> list[dict | None]:
    manifests = [run_manifest_for(path) for path in paths]
    versioned = [manifest for manifest in manifests if manifest is not None]
    if len(versioned) > 1:
        corpora = {item.get("corpus_version") for item in versioned}
        benchmarks = {item.get("benchmark_version") for item in versioned}
        if (len(corpora) > 1 or len(benchmarks) > 1) and not allow_mismatch:
            raise ValueError(
                "Cannot compare runs with different corpus_version or benchmark_version; "
                "pass --allow-mismatch to override."
            )
    return manifests


def _prediction_file(path: str | Path) -> Path | None:
    candidate = Path(path)
    if candidate.is_dir():
        prediction = candidate / "predictions.jsonl"
        return prediction if prediction.is_file() else None
    if candidate.name == "run_manifest.json":
        prediction = candidate.parent / "predictions.jsonl"
        return prediction if prediction.is_file() else None
    return candidate if candidate.is_file() else None


def _count_records(path: Path) -> int:
    try:
        content = path.read_text(encoding="utf-8")
        try:
            parsed = json.loads(content)
            return len(parsed) if isinstance(parsed, list) else 1
        except json.JSONDecodeError:
            return sum(1 for line in content.splitlines() if line.strip())
    except OSError:
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/eval.yaml")
    parser.add_argument("--corpus-version")
    parser.add_argument("--allow-mismatch", action="store_true")
    parser.add_argument("--runs", nargs="+")
    parser.add_argument("--predictions", nargs="+", help="Legacy flat prediction JSON/JSONL files")
    args = parser.parse_args()
    with Path(args.config).open(encoding="utf-8") as file:
        config = yaml.safe_load(file) or {}
    paths = args.runs or args.predictions or config.get("runs") or config.get("prediction_files")
    if not paths:
        parser.error("provide --runs or --predictions (legacy flat files)")
    try:
        manifests = validate_compatible_runs(paths, args.allow_mismatch)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    for path, manifest in zip(paths, manifests):
        prediction = _prediction_file(path)
        count = _count_records(prediction) if prediction else 0
        mode = "versioned" if manifest else "legacy"
        print(f"{path}: {mode}, prediction_records={count}")
    version = args.corpus_version or config.get("corpus_version", "v1")
    print(f"Corpus path: {corpus_paths(version)['chunks']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
