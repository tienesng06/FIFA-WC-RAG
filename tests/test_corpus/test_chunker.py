"""Tests for token-based chunking and provenance metadata."""

import tiktoken
import pytest

from src.corpus.chunker import DocumentChunker


@pytest.fixture
def document() -> dict:
    return {
        "doc_id": "2022_FIFA_World_Cup",
        "year": 2022,
        "page_title": "2022 FIFA World Cup",
        "source_url": "https://en.wikipedia.org/wiki/2022_FIFA_World_Cup",
        "source_file": "2022 FIFA World Cup.txt",
        "text": (
            "The tournament was held in Qatar.\n"
            "== Final ==\n"
            "Argentina defeated France in the final after a penalty shoot-out.\n"
            "== Awards ==\n"
            "Lionel Messi won the Golden Ball award."
        ),
    }


def test_chunk_preserves_document_metadata_and_sections(document: dict) -> None:
    chunks = DocumentChunker(max_tokens=100, overlap=10).chunk(document)

    assert chunks
    assert {chunk.section for chunk in chunks} == {"Introduction", "Final", "Awards"}
    for chunk in chunks:
        assert chunk.doc_id == document["doc_id"]
        assert chunk.year == document["year"]
        assert chunk.page_title == document["page_title"]
        assert chunk.source_url == document["source_url"]
        assert chunk.source_file == document["source_file"]
        assert chunk.text


def test_chunk_token_count_uses_configured_tokenizer(document: dict) -> None:
    chunker = DocumentChunker(max_tokens=12, overlap=3)
    chunks = chunker.chunk(document)
    encoding = tiktoken.get_encoding("cl100k_base")

    assert len(chunks) > 1
    assert all(0 < chunk.token_count <= 12 for chunk in chunks)
    assert all(chunk.token_count == len(encoding.encode(chunk.text)) for chunk in chunks)


def test_chunker_preserves_unknown_year(document: dict) -> None:
    document["year"] = None

    chunks = DocumentChunker(max_tokens=100, overlap=10).chunk(document)

    assert chunks
    assert all(chunk.year is None for chunk in chunks)


def test_chunks_have_unique_ids_and_overlap(document: dict) -> None:
    chunker = DocumentChunker(max_tokens=12, overlap=3)
    chunks = chunker.chunk({**document, "text": "== Results ==\n" + "Argentina won the match. " * 30})
    encoding = tiktoken.get_encoding("cl100k_base")

    assert len({chunk.chunk_id for chunk in chunks}) == len(chunks)
    first_tokens = encoding.encode(chunks[0].text)
    second_tokens = encoding.encode(chunks[1].text)
    assert first_tokens[-3:] == second_tokens[:3]


def test_empty_document_returns_no_chunks() -> None:
    assert DocumentChunker().chunk({"doc_id": "empty", "text": ""}) == []


def test_invalid_chunk_parameters_are_rejected() -> None:
    with pytest.raises(ValueError):
        DocumentChunker(max_tokens=0)
    with pytest.raises(ValueError):
        DocumentChunker(max_tokens=10, overlap=10)


def test_sentence_strategy_keeps_sentences_whole_and_adds_header():
    from src.corpus.chunker import DocumentChunker
    sentences = [f"Sentence number {i} says Brazil won the final in a long and detailed way." for i in range(40)]
    document = {"doc_id": "1970_FIFA_World_Cup", "page_title": "1970 FIFA World Cup", "year": 1970,
                "text": "== Final ==\n" + " ".join(sentences)}
    chunker = DocumentChunker(max_tokens=80, overlap=20, strategy="sentences", context_header=True)
    chunks = chunker.chunk(document)
    assert len(chunks) > 1
    for chunk in chunks:
        assert chunk.text.startswith("1970 FIFA World Cup — Final\n")
        assert chunk.token_count <= 80
        body = chunk.text.split("\n", 1)[1]
        assert body.startswith("Sentence number") and body.endswith("way.")
    first, second = chunks[0].text, chunks[1].text
    assert first.splitlines()[-1].split(". ")[-1] in second  # sentence-level overlap


def test_default_strategy_is_unchanged_token_windows():
    import pytest
    from src.corpus.chunker import DocumentChunker
    with pytest.raises(ValueError):
        DocumentChunker(strategy="paragraphs")
    chunker = DocumentChunker(max_tokens=10, overlap=2)
    chunks = chunker.chunk({"doc_id": "d", "text": "one two three four five six seven eight nine ten eleven twelve"})
    assert chunks[0].text == "one two three four five six seven eight nine ten"


def test_sentence_strategy_keeps_fitting_lines_whole():
    from src.corpus.chunker import DocumentChunker
    lines = [f"1970 FIFA World Cup – Group match {i}: Team A {i}–0 Team B. Venue: Stadium {i}. Attendance: 1,000." for i in range(12)]
    chunker = DocumentChunker(max_tokens=90, overlap=10, strategy="sentences", context_header=True)
    chunks = chunker.chunk({"doc_id": "d", "page_title": "1970 FIFA World Cup", "text": "== Group ==\n" + "\n".join(lines)})
    body = [line for chunk in chunks for line in chunk.text.split("\n")[1:]]
    assert set(body) == set(lines)  # every match line appears whole, never split across chunks
