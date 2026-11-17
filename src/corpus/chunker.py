from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

import tiktoken


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    page_title: str
    source_url: str
    section: str
    text: str
    source_file: str = ""
    year: int | None = None
    token_count: int = 0


class DocumentChunker:
    """Split documents into chunks of at most ``max_tokens`` tokens per section.

    ``strategy="tokens"`` (corpus v1) slides a fixed token window, so chunks can
    start mid-sentence or mid-word. ``strategy="sentences"`` packs whole lines
    and sentences, and ``overlap`` repeats trailing sentences instead of tokens.
    ``context_header=True`` starts every chunk with ``<page title> — <section>``
    so that year-less passages (award lists, tables, match reports) name their
    tournament; the header counts towards ``max_tokens``.
    """

    _HEADING_RE = re.compile(r"^\s*(={2,6})\s*(.*?)\s*\1\s*$")
    _SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"“‘(\[])")
    STRATEGIES = ("tokens", "sentences")

    def __init__(
        self,
        max_tokens: int = 400,
        overlap: int = 50,
        encoding_name: str = "cl100k_base",
        strategy: str = "tokens",
        context_header: bool = False,
    ) -> None:
        if max_tokens <= 0:
            raise ValueError("max_tokens must be greater than zero")
        if overlap < 0 or overlap >= max_tokens:
            raise ValueError("overlap must be non-negative and smaller than max_tokens")
        if strategy not in self.STRATEGIES:
            raise ValueError(f"strategy must be one of {self.STRATEGIES}")
        self.max_tokens = max_tokens
        self.overlap = overlap
        self.strategy = strategy
        self.context_header = context_header
        self.encoding = tiktoken.get_encoding(encoding_name)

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
        source_file = str(document.get("source_file") or "")
        default_section = str(document.get("section") or "Introduction")
        # Metadata belongs to the loader. The chunker only preserves it and
        # does not infer a year from filenames, titles, or chunk text.
        year = document.get("year")

        sections = self._split_sections(text, default_section)
        chunks: list[Chunk] = []
        chunk_number = 1
        for section, section_text in sections:
            if self.strategy == "sentences":
                header = f"{page_title} — {section}\n" if self.context_header else ""
                for chunk_text in self._pack_sentences(section_text, header):
                    chunks.append(Chunk(
                        chunk_id=f"{doc_id}_chunk_{chunk_number:03d}", doc_id=doc_id,
                        page_title=page_title, source_url=source_url, source_file=source_file,
                        section=section, text=chunk_text, year=year,
                        token_count=len(self.encoding.encode(chunk_text)),
                    ))
                    chunk_number += 1
                continue
            tokens = self.encoding.encode(section_text)
            if not tokens:
                continue
            step = self.max_tokens - self.overlap
            start = 0
            while start < len(tokens):
                chunk_tokens = tokens[start : start + self.max_tokens]
                chunk_text = self.encoding.decode(chunk_tokens).strip()
                # Decoding and stripping around an arbitrary token boundary
                # can change re-encoding by one token. Trim the window until
                # the final emitted text satisfies the configured limit.
                while (
                    len(self.encoding.encode(chunk_text)) > self.max_tokens
                    and len(chunk_tokens) > 1
                ):
                    chunk_tokens = chunk_tokens[:-1]
                    chunk_text = self.encoding.decode(chunk_tokens).strip()
                chunks.append(
                    Chunk(
                        chunk_id=f"{doc_id}_chunk_{chunk_number:03d}",
                        doc_id=doc_id,
                        page_title=page_title,
                        source_url=source_url,
                        source_file=source_file,
                        section=section,
                        text=chunk_text,
                        year=year,
                        token_count=len(self.encoding.encode(chunk_text)),
                    )
                )
                chunk_number += 1
                if start + self.max_tokens >= len(tokens):
                    break
                start += step
        return chunks

    def _count(self, text: str) -> int:
        return len(self.encoding.encode(text))

    def _units(self, text: str, budget: int) -> list[tuple[str, bool]]:
        """Packing units as ``(text, starts_new_line)``.

        A line (paragraph, table row, match line) that fits the budget stays whole, so
        chunk boundaries fall between lines; a longer line is split into sentences,
        and an over-long sentence into token windows.
        """
        units = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            if self._count(line) <= budget:
                units.append((line, True))
                continue
            for index, sentence in enumerate(self._SENTENCE_RE.split(line)):
                sentence = sentence.strip()
                if not sentence:
                    continue
                tokens = self.encoding.encode(sentence)
                if len(tokens) <= budget:
                    units.append((sentence, index == 0))
                    continue
                for start in range(0, len(tokens), budget):
                    piece = self.encoding.decode(tokens[start:start + budget]).strip()
                    while self._count(piece) > budget:
                        piece = piece[:-1]
                    units.append((piece, index == 0 and start == 0))
        return units

    def _pack_sentences(self, text: str, header: str) -> list[str]:
        budget = self.max_tokens - self._count(header)
        if budget < 16:
            raise ValueError("context header leaves fewer than 16 tokens per chunk")
        units = self._units(text, budget)
        join = lambda items: "".join(
            ("\n" if new_line else " ") + unit if i else unit for i, (unit, new_line) in enumerate(items)
        )
        chunks, current = [], []
        for unit in units:
            if current and self._count(join(current + [unit])) > budget:
                chunks.append(header + join(current))
                carried = []
                for previous in reversed(current):
                    if self._count(join([previous] + carried)) > self.overlap:
                        break
                    carried.insert(0, previous)
                if len(carried) == len(current):
                    carried = []
                current = carried
                while current and self._count(join(current + [unit])) > budget:
                    current.pop(0)
            current.append(unit)
        if current:
            chunks.append(header + join(current))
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
