"""Dense retrieval using Sentence Transformers and FAISS."""

from __future__ import annotations

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")


import pickle
from pathlib import Path
from typing import Any

import numpy as np
from src.retrieval.base_retriever import BaseRetriever


class DenseRetriever(BaseRetriever):
    """Dense passage retriever using bi-encoder embeddings and a vector index."""

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        normalize_embeddings: bool = True,
        device: str | None = None,
        model: Any | None = None,
        corpus_version: str = "v1",
    ) -> None:
        if not model_name:
            raise ValueError("model_name must not be empty")
        self.model_name = model_name
        self.normalize_embeddings = normalize_embeddings
        self.device = device
        self.corpus_version = corpus_version
        self.model = model or self._load_model()
        self.chunks: list[dict[str, Any]] = []
        self.index: Any | None = None

    def _load_model(self) -> Any:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise ImportError(
                "DenseRetriever requires sentence-transformers. "
                "Install the project dependencies first."
            ) from exc
        kwargs = {} if self.device is None else {"device": self.device}
        return SentenceTransformer(self.model_name, **kwargs)

    @staticmethod
    def _load_faiss() -> Any:
        # Import torch before faiss to avoid OpenMP (segfault on macOS ARM).
        try:
            import torch
        except ImportError:
            pass
        try:
            import faiss
        except ImportError as exc:
            raise ImportError(
                "DenseRetriever requires faiss-cpu (or faiss-gpu). "
                "Install the project dependencies first."
            ) from exc
        return faiss

    def _encode(self, texts: list[str]) -> np.ndarray:
        embeddings = self.model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=self.normalize_embeddings,
            show_progress_bar=False,
        )
        array = np.asarray(embeddings, dtype="float32")
        if array.ndim == 1:
            array = array.reshape(1, -1)
        if array.ndim != 2 or array.shape[0] != len(texts):
            raise ValueError("Embedding model returned an invalid shape")
        if not np.isfinite(array).all():
            raise ValueError("Embedding model returned non-finite values")
        return array

    def build_index(self, chunks: list[dict[str, Any]]) -> None:
        if not chunks:
            raise ValueError("Cannot index an empty corpus")

        prepared: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for chunk in chunks:
            for field in ("chunk_id", "doc_id", "text"):
                value = chunk.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"Missing or invalid field: {field}")
            chunk_id = chunk["chunk_id"]
            if chunk_id in seen_ids:
                raise ValueError(f"Duplicate chunk_id: {chunk_id}")
            seen_ids.add(chunk_id)
            prepared.append(dict(chunk))

        embeddings = self._encode([chunk["text"] for chunk in prepared])
        faiss = self._load_faiss()
        index = faiss.IndexFlatIP(embeddings.shape[1])
        index.add(embeddings)

        self.chunks = prepared
        self.index = index

    def retrieve(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        if self.index is None:
            raise RuntimeError("Build or load the index before retrieval")
        if not isinstance(query, str):
            raise TypeError("query must be a string")
        if type(top_k) is not int or top_k <= 0:
            raise ValueError("top_k must be a positive integer")
        if not query.strip():
            return []

        query_embedding = self._encode([query])
        scores, indices = self.index.search(query_embedding, min(top_k, len(self.chunks)))
        results: list[dict[str, Any]] = []
        for score, index in zip(scores[0], indices[0]):
            if index < 0:
                continue
            results.append({**self.chunks[int(index)], "score": float(score)})
        return results

    def save(self, index_dir: str | Path) -> None:
        if self.index is None:
            raise RuntimeError("Build the index before saving")
        directory = Path(index_dir)
        directory.mkdir(parents=True, exist_ok=True)
        faiss = self._load_faiss()
        temp_index = directory / "dense.faiss.tmp"
        faiss.write_index(self.index, str(temp_index))
        temp_index.replace(directory / "dense.faiss")

        payload = {
            "version": 1,
            "corpus_version": self.corpus_version,
            "model_name": self.model_name,
            "normalize_embeddings": self.normalize_embeddings,
            "device": self.device,
            "chunks": self.chunks,
        }
        temp_metadata = directory / "dense.pkl.tmp"
        with temp_metadata.open("wb") as file:
            pickle.dump(payload, file, protocol=pickle.HIGHEST_PROTOCOL)
        temp_metadata.replace(directory / "dense.pkl")

    @classmethod
    def load(
        cls,
        index_dir: str | Path,
        model: Any | None = None,
        corpus_version: str = "v1",
    ) -> "DenseRetriever":
        directory = Path(index_dir)
        faiss = cls._load_faiss()
        with (directory / "dense.pkl").open("rb") as file:
            payload = pickle.load(file)
        if payload.get("version") != 1:
            raise ValueError("Unsupported Dense index version")
        stored_version = payload.get("corpus_version", "v1")
        if stored_version != corpus_version:
            raise ValueError(
                f"Dense index corpus_version mismatch: requested {corpus_version}, "
                f"index contains {stored_version}"
            )

        retriever = cls(
            model_name=payload["model_name"],
            normalize_embeddings=payload["normalize_embeddings"],
            device=payload.get("device"),
            model=model,
            corpus_version=stored_version,
        )
        retriever.chunks = payload["chunks"]
        retriever.index = faiss.read_index(str(directory / "dense.faiss"))
        if retriever.index.ntotal != len(retriever.chunks):
            raise ValueError("Dense index and metadata have different sizes")
        return retriever
