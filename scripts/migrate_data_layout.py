"""Move the original corpus and indices into versioned V1 directories.

The operation is idempotent and refuses to overwrite any destination. Run it
from any directory; by default paths are rooted at this repository.
"""

from __future__ import annotations

import argparse
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def move_file(source: Path, destination: Path, dry_run: bool) -> str:
    if not source.exists():
        return f"SKIP missing source: {source}"
    if destination.exists():
        return f"SKIP destination exists (left source untouched): {destination}"
    if dry_run:
        return f"DRY RUN: {source} -> {destination}"
    destination.parent.mkdir(parents=True, exist_ok=True)
    source.rename(destination)
    return f"MOVED: {source} -> {destination}"


def move_directory_contents(source: Path, destination: Path, dry_run: bool) -> list[str]:
    if not source.exists():
        return [f"SKIP missing source: {source}"]
    destination.mkdir(parents=True, exist_ok=True) if not dry_run else None
    actions = []
    for item in sorted(source.iterdir()):
        actions.append(move_file(item, destination / item.name, dry_run))
    if not dry_run and source.exists() and not any(source.iterdir()):
        source.rmdir()
    return actions


def migrate(root: Path, dry_run: bool = False) -> list[str]:
    actions: list[str] = []
    raw = root / "data/raw"
    raw_target = raw / "kaggle"
    if raw.exists():
        for path in sorted(raw.glob("*.txt")):
            actions.append(move_file(path, raw_target / path.name, dry_run))
    else:
        actions.append(f"SKIP missing source directory: {raw}")

    actions.append(
        move_file(
            root / "data/processed/chunks.jsonl",
            root / "data/processed/v1/chunks.jsonl",
            dry_run,
        )
    )
    for name in ("bm25", "dense"):
        actions.extend(
            move_directory_contents(
                root / "data/indices" / name,
                root / "data/indices/v1" / name,
                dry_run,
            )
        )
    return actions


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    for action in migrate(args.root.resolve(), args.dry_run):
        print(action)


if __name__ == "__main__":
    main()
