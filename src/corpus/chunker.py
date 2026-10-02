from __future__ import annotations

import re
from dataclasses import dataclass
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

    _HEADING_RE = re.compile(r"^\s*(={2,6})\s*(.*?)\s*\1\s*$")

    def __init__(self, max_tokens: int = 400, overlap: int = 50) -> None:
        if max_tokens <= 0:
            raise ValueError("max_tokens must be greater than zero")
        if overlap < 0 or overlap >= max_tokens:
            raise ValueError("overlap must be non-negative and smaller than max_tokens")
        self.max_tokens = max_tokens
        self.overlap = overlap

    def chunk(self, document: dict) -> List[Chunk]:
        """Chunk one document and retain its provenance metadata.

        ``document`` is expected to contain ``text`` and may contain
        ``doc_id``, ``page_title``, ``source_url`` and ``section``.  Section
        headings in ``text`` are parsed automatically; a document without
        headings is assigned the supplied section or ``Introduction``.
        """
        if not isinstance(document, dict):
            raise TypeError("document must be a dictionary")
        text = document.get("text", "")
        if not isinstance(text, str):
            raise TypeError("document['text'] must be a string")
        if not text.strip():
            return []

        doc_id = str(document.get("doc_id") or document.get("page_title") or "document")
        page_title = str(document.get("page_title") or doc_id)
        source_url = str(document.get("source_url") or "")
        default_section = str(document.get("section") or "Introduction")

        sections = self._split_sections(text, default_section)
        chunks: list[Chunk] = []
        chunk_number = 1
        for section, section_text in sections:
            tokens = section_text.split()
            if not tokens:
                continue
            step = self.max_tokens - self.overlap
            start = 0
            while start < len(tokens):
                chunk_tokens = tokens[start : start + self.max_tokens]
                chunks.append(
                    Chunk(
                        chunk_id=f"{doc_id}_chunk_{chunk_number:03d}",
                        doc_id=doc_id,
                        page_title=page_title,
                        source_url=source_url,
                        section=section,
                        text=" ".join(chunk_tokens),
                        token_count=len(chunk_tokens),
                    )
                )
                chunk_number += 1
                if start + self.max_tokens >= len(tokens):
                    break
                start += step
        return chunks

    def _split_sections(self, text: str, default_section: str) -> list[tuple[str, str]]:
        """Return ``(section title, body)`` pairs from heading-marked text."""
        sections: list[tuple[str, list[str]]] = []
        current_section = default_section
        current_lines: list[str] = []
        for line in text.splitlines():
            match = self._HEADING_RE.match(line)
            if match:
                if current_lines:
                    sections.append((current_section, current_lines))
                current_section = match.group(2).strip() or default_section
                current_lines = []
            else:
                current_lines.append(line)
        if current_lines:
            sections.append((current_section, current_lines))
        return [(section, "\n".join(lines)) for section, lines in sections]
