from abc import ABC, abstractmethod
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.parse import quote

import requests

from src.corpus.wiki_html import html_to_text

class BaseLoader(ABC):
    """Define the common interface for document loaders"""

    @abstractmethod
    def load(self) -> list[dict]:
        """Return a list of documents"""
        raise NotImplementedError


def canonical_doc_id(title_or_filename: str) -> str:
    """Return the stable document ID used by the original V1 corpus."""
    value = Path(str(title_or_filename)).name
    if value.lower().endswith(".txt"):
        value = value[:-4]
    return value.replace(" ", "_")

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
            doc_id = canonical_doc_id(path.name)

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


class WikipediaLoader(BaseLoader):
    """Fetch selected Wikipedia pages or read a saved daily snapshot.

    ``api: extract`` (default) stores the plain-text extract, as corpus v1 did.
    ``api: parse`` stores the rendered article HTML (``raw_format: html``) and
    converts it with :func:`src.corpus.wiki_html.html_to_text`, which keeps
    infoboxes, tables and match boxes. Conversion runs at load time, so the
    converter can change without refetching the snapshot.
    """

    API_URL = "https://en.wikipedia.org/w/api.php"

    def __init__(
        self,
        pages: list[str] | None = None,
        config: dict | None = None,
        raw_root: str | Path = "data/raw/wikipedia",
        snapshot_dir: str | Path | None = None,
        session=None,
        sleep=time.sleep,
    ) -> None:
        self.config = config or {}
        self.pages = pages or self.config.get("pages", [])
        self.raw_root = Path(raw_root)
        self.snapshot_dir = Path(snapshot_dir) if snapshot_dir else None
        self.session = session or requests
        self.sleep = sleep
        self.user_agent = self.config.get("user_agent")
        self.delay_seconds = float(self.config.get("delay_seconds", 1.0))
        self.max_retries = int(self.config.get("max_retries", 3))
        self.timeout = float(self.config.get("timeout_seconds", 30))
        self.api = self.config.get("api", "extract")
        if self.api not in ("extract", "parse"):
            raise ValueError("api must be 'extract' or 'parse'")
        if not self.snapshot_dir and not self.user_agent:
            raise ValueError("WikipediaLoader requires an explicit user_agent in config")
        if self.delay_seconds < 0 or self.max_retries < 0:
            raise ValueError("delay_seconds and max_retries must be non-negative")

    def load(self) -> list[dict]:
        if self.snapshot_dir:
            return self._load_snapshot(self.snapshot_dir)
        if not self.pages:
            raise ValueError("WikipediaLoader requires at least one page title")

        snapshot_dir = self.raw_root / datetime.now().date().isoformat()
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        docs: list[dict] = []
        manifest_pages = []
        fetched_any = False
        for title in self.pages:
            doc_id = canonical_doc_id(title)
            saved = snapshot_dir / f"{doc_id}.json"
            if saved.is_file():
                # Resume an interrupted fetch of the same day without re-requesting the page.
                raw_record = json.loads(saved.read_text(encoding="utf-8"))
                if raw_record.get("raw_format", "text") == ("html" if self.api == "parse" else "text"):
                    docs.append(self._to_document(raw_record))
                    manifest_pages.append({key: raw_record.get(key) for key in (
                        "doc_id", "source_url", "revision_id", "fetched_at", "content_sha256"
                    )})
                    continue
            if fetched_any and self.delay_seconds:
                self.sleep(self.delay_seconds)
            fetched_any = True
            payload = self._fetch(title)
            default_url = "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_"))
            if self.api == "parse":
                page = payload["parse"]
                content = page.get("text", "")
                revision_id = page.get("revid")
                source_url = default_url
            else:
                pages = payload["query"]["pages"]
                page = pages[0] if isinstance(pages, list) else next(iter(pages.values()))
                content = page.get("extract", "")
                revision_id = page.get("revisions", [{}])[0].get("revid")
                source_url = page.get("fullurl") or default_url
            if not content.strip():
                raise ValueError(f"Wikipedia API returned empty content for {title!r}")
            fetched_at = datetime.now(timezone.utc).isoformat()
            raw_record = {
                "doc_id": doc_id,
                "page_title": title,
                "source_type": "wikipedia",
                "source_url": source_url,
                "revision_id": revision_id,
                "raw_format": "html" if self.api == "parse" else "text",
                "fetched_at": fetched_at,
                "content_sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
                "raw_content": content,
            }
            (snapshot_dir / f"{doc_id}.json").write_text(
                json.dumps(raw_record, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            docs.append(self._to_document(raw_record))
            manifest_pages.append({key: raw_record[key] for key in (
                "doc_id", "source_url", "revision_id", "fetched_at", "content_sha256"
            )})
        manifest = {"source_type": "wikipedia", "api": self.api, "fetched_at": datetime.now(timezone.utc).isoformat(), "pages": manifest_pages}
        (snapshot_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return docs

    def _fetch(self, title: str) -> dict:
        if self.api == "parse":
            params = {"action": "parse", "page": title, "prop": "text|revid", "redirects": 1,
                      "format": "json", "formatversion": 2}
        else:
            params = self._extract_params(title)
        return self._get(params, title)

    @staticmethod
    def _extract_params(title: str) -> dict:
        return {
            "action": "query",
            "prop": "extracts|revisions|info",
            "explaintext": 1,
            "rvprop": "ids",
            "rvslots": "main",
            "inprop": "url",
            "format": "json",
            "formatversion": 2,
            "titles": title,
        }

    def _get(self, params: dict, title: str) -> dict:
        headers = {"User-Agent": self.user_agent}
        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self.session.get(
                    self.API_URL, params=params, headers=headers, timeout=self.timeout
                )
                response.raise_for_status()
                return response.json()
            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                if attempt == self.max_retries:
                    break
                wait = min(2 ** attempt, 8)
                response = getattr(exc, "response", None)
                if response is not None and response.status_code == 429:
                    retry_after = response.headers.get("Retry-After", "")
                    wait = int(retry_after) if retry_after.isdigit() else 15 * (attempt + 1)
                    wait = min(wait, 120)
                self.sleep(wait)
        raise RuntimeError(f"Failed to fetch Wikipedia page {title!r} after retries") from last_error

    @staticmethod
    def _to_document(record: dict) -> dict:
        title = record.get("page_title") or record["doc_id"].replace("_", " ")
        return {
            "doc_id": record["doc_id"],
            "year": TxtFileLoader._extract_year(title),
            "page_title": title,
            "source_url": record["source_url"],
            "source_file": f"{record['doc_id']}.json",
            "text": (html_to_text(record["raw_content"], title) if record.get("raw_format") == "html"
                     else record["raw_content"]),
            "source_type": "wikipedia",
            "revision_id": record.get("revision_id"),
        }

    @classmethod
    def _load_snapshot(cls, snapshot_dir: Path) -> list[dict]:
        if not snapshot_dir.is_dir():
            raise FileNotFoundError(f"Wikipedia snapshot folder not found: {snapshot_dir}")
        docs = []
        for path in sorted(snapshot_dir.glob("*.json")):
            if path.name == "manifest.json":
                continue
            record = json.loads(path.read_text(encoding="utf-8"))
            expected = record.get("content_sha256")
            actual = hashlib.sha256(record["raw_content"].encode("utf-8")).hexdigest()
            if expected != actual:
                raise ValueError(f"Snapshot content SHA-256 mismatch: {path}")
            docs.append(cls._to_document(record))
        if not docs:
            raise FileNotFoundError(f"No Wikipedia page snapshots found in {snapshot_dir}")
        return docs
