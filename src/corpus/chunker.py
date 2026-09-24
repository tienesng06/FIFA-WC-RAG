"""
chunker.py — Split cleaned documents into overlapping fixed-size chunks.

Each chunk inherits the parent document's metadata plus its own chunk_id.
"""

from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Chunk:
    """A single text chunk with full provenance metadata."""

    chunk_id: str          # e.g. "1930_wc__0042"
    doc_id: str            # parent document ID
    title: str             # Wikipedia page title
    url: str               # source URL
    section: str           # section heading (if available)
    text: str              # chunk text
    token_count: int = 0
    extra: dict = field(default_factory=dict)


# TODO (Phase 1 – Step 3):
#   1. Implement a token-aware sliding-window chunker (default: 400 tokens,
#      50-token overlap).
#   2. Preserve section headings as context prefixes where possible.
#   3. Assign deterministic chunk_ids: f"{doc_id}__{chunk_index:04d}".
#   4. Save the resulting list of Chunk objects to data/corpus/ as a single
#      JSONL file (one JSON object per line).


def chunk_document(doc: dict, chunk_size: int = 400, overlap: int = 50) -> list[Chunk]:
    """Split a cleaned document dict into a list of Chunk objects."""
    raise NotImplementedError("TODO: implement chunker (Phase 1)")


def chunk_all(input_dir: str, output_path: str, chunk_size: int = 400, overlap: int = 50) -> None:
    """Chunk every cleaned document and write corpus JSONL to *output_path*."""
    raise NotImplementedError("TODO: implement batch chunking (Phase 1)")
