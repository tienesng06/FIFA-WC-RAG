"""Load the fixed, local World Cup Wikipedia corpus for phase 1."""

from __future__ import annotations

import hashlib
import re
from abc import ABC, abstractmethod
from pathlib import Path


_YEAR_RE = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")


class BaseLoader(ABC):
    """A source loader returns documents with stable IDs and provenance."""

    @abstractmethod
    def load(self) -> list[dict]:
        """Return documents ready for cleaning and chunking."""


class TxtFileLoader(BaseLoader):
    """Load one men's World Cup tournament per UTF-8 text file.

    The page title and canonical URL are inferred from the year in the filename.
    The supplied text is kept intact so the cleaner and chunker can process it.
    """

    def __init__(self, raw_dir: str | Path) -> None:
        self.raw_dir = Path(raw_dir)

    def load(self) -> list[dict]:
        if not self.raw_dir.is_dir():
            raise FileNotFoundError(f"Corpus directory does not exist: {self.raw_dir}")

        paths = sorted(self.raw_dir.rglob("*.txt"))
        if not paths:
            raise FileNotFoundError(f"No .txt corpus files found in {self.raw_dir}")

        documents: list[dict] = []
        seen_years: dict[int, Path] = {}
        for path in paths:
            match = _YEAR_RE.search(path.stem)
            if match is None:
                raise ValueError(f"Cannot identify a World Cup year in filename: {path}")
            year = int(match.group())
            if year in seen_years:
                raise ValueError(
                    f"Two tournament files have year {year}: {seen_years[year]} and {path}"
                )
            seen_years[year] = path

            raw_bytes = path.read_bytes()
            text = raw_bytes.decode("utf-8-sig")
            if not text.strip():
                raise ValueError(f"Corpus file is empty: {path}")

            page_id = f"{year}_FIFA_World_Cup"
            documents.append(
                {
                    "doc_id": page_id,
                    "year": year,
                    "page_title": f"{year} FIFA World Cup",
                    "source_url": f"https://en.wikipedia.org/wiki/{page_id}",
                    "source_file": str(path.relative_to(self.raw_dir)),
                    "source_sha256": hashlib.sha256(raw_bytes).hexdigest(),
                    "text": text,
                }
            )
        return documents
