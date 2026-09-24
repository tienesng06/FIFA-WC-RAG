"""
cleaner.py — Clean and normalize raw Wikipedia documents.

Removes: markup, navigation text, reference sections, infobox noise,
         duplicate content, and irrelevant tables.
"""

from __future__ import annotations

# TODO (Phase 1 – Step 2):
#   1. Load each raw JSON document from data/raw/.
#   2. Strip Wikipedia markup and HTML tags (use BeautifulSoup / regex).
#   3. Remove "References", "See also", "External links" sections.
#   4. Decide on table handling:
#         Option A — exclude tables entirely (simplest).
#         Option B — convert table rows to textual statements.
#      Document this choice; it affects what questions the benchmark can contain.
#   5. Normalize whitespace and Unicode.
#   6. Save cleaned documents to data/processed/ (same JSON schema, add
#      "cleaned": true flag).


def clean_document(raw_text: str) -> str:
    """Return a cleaned version of *raw_text*."""
    raise NotImplementedError("TODO: implement text cleaning (Phase 1)")


def clean_all(input_dir: str, output_dir: str) -> None:
    """Clean every raw document in *input_dir* and write to *output_dir*."""
    raise NotImplementedError("TODO: implement batch cleaning (Phase 1)")
