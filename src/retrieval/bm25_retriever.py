"""
bm25_retriever.py — Phase 3, Baseline A.
Sparse lexical retrieval using BM25 (rank-bm25).
"""
import pickle
from pathlib import Path

from rank_bm25 import BM25Okapi

from src.retrieval.base_retriever import BaseRetriever
from src.utils.text_utils import tokenise

class BM25Retriever(BaseRetriever):
    def __init__(self, k1: float = 1.5, b: float = 0.75, corpus_version: str = "v1"):
        if k1<=0 or not 0<=b<=1:
            raise ValueError("Require k1>0 and 0<=b<=1.")

        self.k1 = k1
        self.b = b
        self.corpus_version = corpus_version
        self.chunks = []
        self.model = None

    def build_index(self, chunks: list[dict]) -> None:
        if not chunks:
            raise ValueError("Cannot index an empty corpus.")

        prepared = []
        tokens = []
        seen_ids = set()

        for chunk in chunks:
            for field in ("chunk_id", "doc_id", "text"):
                value = chunk.get(field)

                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"Missing or invalid field: {field}")

            chunk_id = chunk["chunk_id"]

            if chunk_id in seen_ids:
                raise ValueError(f"Duplicate chunk_id: {chunk_id}")

            words = tokenise(chunk["text"])

            if not words:
                raise ValueError(f"No searchable tokens: {chunk_id}")

            seen_ids.add(chunk_id)
            prepared.append(dict(chunk))
            tokens.append(words)

        model = BM25Okapi(tokens,k1=self.k1, b=self.b)

        self.chunks = prepared
        self.model = model

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        if self.model is None:
            raise RuntimeError("Build or load the index before retreval.")

        if type(top_k) is not int or top_k<=0:
            raise ValueError("top_k must be a positive integer.")

        query_tokens = tokenise(query)

        if not any(word in self.model.idf for word in query_tokens):
            return []

        scores = self.model.get_scores(query_tokens)

        ranked_indices = sorted(
            range(len(self.chunks)),
            key=lambda index:float(scores[index]),
            reverse=True,
        )[:top_k]

        return [
            {**self.chunks[index], "score": float(scores[index])}
            for index in ranked_indices
        ]

    def save(self, index_dir: str | Path) -> None:
        if self.model is None:
            raise RuntimeError("Build the index before saving.")

        directory = Path(index_dir)
        directory.mkdir(parents=True, exist_ok=True)

        payload = {
            "version": 1,
            "corpus_version": self.corpus_version,
            "k1": self.k1,
            "b": self.b,
            "chunks": self.chunks,
            "model": self.model,
        }

        temp_path = directory / "bm25.pkl.tmp"

        with temp_path.open("wb") as file:
            pickle.dump(payload, file, protocol=pickle.HIGHEST_PROTOCOL)

        temp_path.replace(directory/"bm25.pkl")

    @classmethod
    def load(cls, index_dir: str | Path, corpus_version: str = "v1") -> "BM25Retriever":
        """Load only a trusted index created by this project. """
        path = Path(index_dir) / "bm25.pkl"
        with path.open("rb") as file:
            payload = pickle.load(file)

        if payload["version"] != 1:
            raise ValueError("Unsupported BM25 index version")

        stored_version = payload.get("corpus_version", "v1")
        if stored_version != corpus_version:
            raise ValueError(
                f"BM25 index corpus_version mismatch: requested {corpus_version}, "
                f"index contains {stored_version}"
            )

        retriever = cls(k1=payload["k1"], b=payload["b"], corpus_version=stored_version)
        retriever.chunks = payload["chunks"]
        retriever.model = payload["model"]

        return retriever

    

    
        
        


    

                
