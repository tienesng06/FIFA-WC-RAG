"""
collector.py — Fetch FIFA World Cup Wikipedia pages and save raw content.

Usage:
    python -m src.corpus.collector --output data/raw/
"""

from __future__ import annotations

# TODO (Phase 1 – Step 1):
#   1. Define the list of target Wikipedia page titles (all World Cup editions,
#      finals, host-country pages, etc.).
#   2. Use the MediaWiki REST API or the `wikipedia-api` library to fetch each
#      page's plain text and HTML.
#   3. Save each page as a JSON file with metadata:
#         {
#           "doc_id":    "<slug>",
#           "title":     "<page title>",
#           "url":       "<wikipedia URL>",
#           "text":      "<full plain text>",
#           "fetched_at": "<ISO timestamp>"
#         }
#   4. Implement a simple --force flag to re-fetch already saved pages.


def collect(output_dir: str, force: bool = False) -> None:
    """Fetch all target pages and write them to *output_dir*."""
    raise NotImplementedError("TODO: implement corpus collection (Phase 1)")
