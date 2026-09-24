"""
chunker.py — Phase 1, Step 3.
Splits cleaned documents into overlapping token-level chunks.
Each chunk retains source metadata (page title, URL, section, doc_id, chunk_id).
"""
from dataclasses import dataclass, field
from typing import List


@dataclass
class Chunk:
    """A single text chunk with full provenance metadata."""

    chunk_id: str
    doc_id: str
    page_title: str
    source_url: str
    section: str
    text: str
    token_count: int = 0


class DocumentChunker:
    """Splits a cleaned document into overlapping chunks."""

    def chunk(self, document: dict) -> List[Chunk]:
        pass
