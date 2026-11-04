"""
io_utils.py — JSON/JSONL read-write helpers and path utilities.
"""
import json
from pathlib import Path
from typing import Any, List


def load_json(path: str) -> Any:
    pass


def save_json(data: Any, path: str, indent: int = 2) -> None:
    pass


def load_jsonl(path: str) -> List[dict]:
    pass


def save_jsonl(data: List[dict], path: str) -> None:
    pass
