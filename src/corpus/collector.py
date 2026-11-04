from abc import ABC, abstractmethod
from pathlib import Path
import re

class BaseLoader(ABC):
    """Define the common interface for document loaders"""

    @abstractmethod
    def load(self) -> list[dict]:
        """Return a list of documents"""
        raise NotImplementedError

class TxtFileLoader(BaseLoader):
    """Load docoments from local UTF-8 text files"""

    def __init__(self, raw_dir: str | Path) -> None:
        self.raw_dir = Path(raw_dir)

    def load(self) -> list[dict]:
        if not self.raw_dir.is_dir():
            raise FileNotFoundError(f"Input directory does not exist: {self.raw_dir}")

        paths = sorted(
            path
            for path in self.raw_dir.glob("*.txt")
            if path.is_file()
        )

        if not paths:
            raise FileNotFoundError(f"No .txt file found in: {self.raw_dir}")
        documents = []
        seen_ids = set()

        for path in paths:
            page_title = path.stem
            doc_id = page_title.replace(" ", "_")

            if doc_id in seen_ids:
                raise ValueError(f"Duplicate document ID found: {doc_id}")

            text = path.read_text(encoding="utf-8-sig")

            if not text.strip():
                raise ValueError(f"Empty text file: {path}")

            document = {
                "doc_id": doc_id,
                "year": self._extract_year(page_title),
                "page_title": page_title,
                "source_url" : f"https://en.wikipedia.org/wiki/{doc_id}",
                "source_file": path.name,
                "text": text,

            }

            documents.append(document)
            seen_ids.add(doc_id)

        return documents

    @staticmethod
    def _extract_year(page_title: str) -> int | None:
        """Extract a year from source metadata, never from the file path."""
        match = re.search(r"\b(19|20)\d{2}\b", page_title)
        return int(match.group(0)) if match else None
