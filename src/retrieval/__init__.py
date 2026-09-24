"""
retrieval — Retrieval backends and retriever interface.

Modules:
    base        : Abstract Retriever interface.
    bm25        : BM25 sparse retriever (rank-bm25).
    dense       : Dense retriever (Sentence Transformers + FAISS).
    hybrid      : Hybrid BM25 + dense retriever (optional).
    reranker    : Cross-encoder reranker (optional).
"""
