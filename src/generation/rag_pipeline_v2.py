"""RAG V2 orchestration: decompose, retrieve per sub-question, merge, generate.

Pipeline (PLAN.md, Week 6):

    question -> decomposer.decompose() -> sub-questions
    each retrieval query -> retriever.retrieve(query, top_k)
    merge: deduplicate by chunk_id, keep a trace of which query found each passage
    merged evidence -> the unchanged V1 PromptBuilder / Generator / citation checks

Generation and citation validation are delegated to RAGPipelineV1, run over the
merged evidence, so V1 and V2 differ only in how the evidence is gathered.

Decomposer contract (implemented by Member A in query_decomposer.py; the
orchestration only depends on this shape):

    decomposer.decompose(question: str) -> dict with
        "sub_questions": list[str]        # required, non-empty strings
        "raw_response":  str              # optional, kept in the record
        "metadata":      dict | None      # optional, e.g. tokens and cost_usd
        "status":        str              # optional, e.g. "success" / "fallback"
        "error":         str | None       # optional, set when the decomposer fell back

A plain list of strings is also accepted. If decompose() raises or returns
an empty/malformed result, ``on_decomposition_failure`` decides what happens:
"fallback" (default) retrieves with the original question only and records why;
"error" marks the record as failed without calling the generator.
"""

from __future__ import annotations

from src.generation.rag_pipeline import RAGPipelineV1

FAILURE_POLICIES = ("fallback", "error")


class _FixedRetriever:
    """Hand the already-merged evidence to RAGPipelineV1 unchanged."""

    def __init__(self, passages: list[dict]):
        self.passages = passages

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        return list(self.passages)


class DecompositionError(ValueError):
    """The decomposer output does not satisfy the contract."""


def normalise_decomposition(output, max_sub_questions: int) -> dict:
    """Validate decomposer output and return it in the dict form above.

    Raises DecompositionError for empty or malformed output. Duplicate
    sub-questions (case/whitespace-insensitive) are dropped; more than
    ``max_sub_questions`` is an error rather than a silent truncation.
    """
    if isinstance(output, list):
        output = {"sub_questions": output}
    if not isinstance(output, dict):
        raise DecompositionError(f"decompose() returned {type(output).__name__}, expected dict or list.")
    subs = output.get("sub_questions")
    if not isinstance(subs, list):
        raise DecompositionError("sub_questions must be a list.")
    cleaned, seen = [], set()
    for sub in subs:
        if not isinstance(sub, str) or not sub.strip():
            raise DecompositionError("Every sub-question must be a non-empty string.")
        key = " ".join(sub.lower().split())
        if key not in seen:
            seen.add(key)
            cleaned.append(sub.strip())
    if not cleaned:
        raise DecompositionError("Decomposition produced no sub-questions.")
    if len(cleaned) > max_sub_questions:
        raise DecompositionError(
            f"Decomposition produced {len(cleaned)} sub-questions; the maximum is {max_sub_questions}.")
    return {**output, "sub_questions": cleaned}


def merge_passages(per_query: list[list[dict]], max_evidence: int | None = None) -> list[dict]:
    """Deduplicate passages by chunk_id with round-robin rank order.

    Rank 1 of every query comes first (in query order), then rank 2, and so on,
    so no single query crowds out the others. Each merged passage carries
    ``retrieved_by``: every (query_index, rank, score) that returned it.
    """
    merged: dict[str, dict] = {}
    order: list[str] = []
    depth = max((len(p) for p in per_query), default=0)
    for rank in range(1, depth + 1):
        for query_index, passages in enumerate(per_query):
            if rank > len(passages):
                continue
            passage = passages[rank - 1]
            chunk_id = passage["chunk_id"]
            hit = {"query_index": query_index, "rank": rank, "score": passage.get("score")}
            if chunk_id not in merged:
                merged[chunk_id] = {**passage, "retrieved_by": []}
                order.append(chunk_id)
            merged[chunk_id]["retrieved_by"].append(hit)
    result = [merged[cid] for cid in order]
    return result[:max_evidence] if max_evidence is not None else result


class RAGPipelineV2:
    """Run one compositional question with per-sub-question retrieval."""

    VERSION = "rag-v2-001"

    def __init__(
        self,
        retriever,
        generator,
        prompt_builder,
        decomposer,
        *,
        max_sub_questions: int = 4,
        include_original_question: bool = True,
        max_evidence: int | None = None,
        on_decomposition_failure: str = "fallback",
    ):
        if type(max_sub_questions) is not int or max_sub_questions < 1:
            raise ValueError("max_sub_questions must be a positive integer.")
        if max_evidence is not None and (type(max_evidence) is not int or max_evidence < 1):
            raise ValueError("max_evidence must be a positive integer or None.")
        if on_decomposition_failure not in FAILURE_POLICIES:
            raise ValueError(f"on_decomposition_failure must be one of {FAILURE_POLICIES}.")
        self.retriever = retriever
        self.generator = generator
        self.prompt_builder = prompt_builder
        self.decomposer = decomposer
        self.max_sub_questions = max_sub_questions
        self.include_original_question = include_original_question
        self.max_evidence = max_evidence
        self.on_decomposition_failure = on_decomposition_failure

    def settings(self) -> dict:
        """Public settings for run metadata."""
        return {
            "pipeline_version": self.VERSION,
            "max_sub_questions": self.max_sub_questions,
            "include_original_question": self.include_original_question,
            "max_evidence": self.max_evidence,
            "on_decomposition_failure": self.on_decomposition_failure,
        }

    def decompose(self, question: str) -> dict:
        """Call the decomposer and return a decomposition trace (never raises)."""
        trace = {"sub_questions": [], "status": "success", "error": None,
                 "raw_response": "", "metadata": None}
        try:
            output = normalise_decomposition(self.decomposer.decompose(question), self.max_sub_questions)
        except Exception as exc:
            trace["raw_response"] = getattr(exc, "raw_response", "") or ""
            trace["metadata"] = getattr(exc, "metadata", None)
            trace["status"] = "failed"
            trace["error"] = f"{type(exc).__name__}: {exc}"
            return trace
        trace["sub_questions"] = output["sub_questions"]
        trace["raw_response"] = output.get("raw_response") or ""
        trace["metadata"] = output.get("metadata")
        if output.get("status") not in (None, "success"):
            trace["status"] = output["status"]
            trace["error"] = output.get("error")
        return trace

    def retrieval_queries(self, question: str, sub_questions: list[str]) -> list[dict]:
        queries = [{"query": question.strip(), "is_original": True}] if self.include_original_question else []
        known = {" ".join(question.lower().split())} if self.include_original_question else set()
        for sub in sub_questions:
            if " ".join(sub.lower().split()) not in known:
                queries.append({"query": sub, "is_original": False})
        if not queries:  # include_original_question=False and decomposition failed
            queries.append({"query": question.strip(), "is_original": True})
        return [{"query_index": i, **q} for i, q in enumerate(queries)]

    def gather_evidence(self, question: str, top_k: int = 5) -> tuple[dict, list[dict], str | None]:
        """Decompose and retrieve; return (v2 trace, merged evidence, error or None).

        ``top_k`` is the depth retrieved for each query; the merged evidence can
        hold up to (number of queries x top_k) passages unless max_evidence is set.
        No generator call happens here, so dry runs use this directly.
        """
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be a non-empty string.")
        if type(top_k) is not int or top_k <= 0:
            raise ValueError("top_k must be a positive integer.")

        decomposition = self.decompose(question)
        trace = {"pipeline": "v2", "pipeline_version": self.VERSION, "decomposition": decomposition,
                 "retrieval_queries": [], "sub_question_retrievals": [], "evidence_stats": None}
        if decomposition["status"] == "failed":
            if self.on_decomposition_failure == "error":
                return trace, [], f"Decomposition failed: {decomposition['error']}"
            decomposition["status"] = "fallback"

        queries = self.retrieval_queries(question, decomposition["sub_questions"])
        trace["retrieval_queries"] = queries
        per_query = []
        try:
            for q in queries:
                passages = self.retriever.retrieve(q["query"], top_k=top_k)
                if not isinstance(passages, list):
                    raise TypeError("Retriever must return a list of passages.")
                per_query.append(passages)
                trace["sub_question_retrievals"].append({
                    **q,
                    "passages": [{"chunk_id": p["chunk_id"], "doc_id": p.get("doc_id"),
                                  "rank": rank, "score": p.get("score")}
                                 for rank, p in enumerate(passages, start=1)],
                })
        except Exception as exc:
            return trace, [], f"{type(exc).__name__}: {exc}"

        merged = merge_passages(per_query, self.max_evidence)
        trace["evidence_stats"] = {
            "n_queries": len(queries),
            "n_retrieved": sum(len(p) for p in per_query),
            "n_unique": len({p["chunk_id"] for ps in per_query for p in ps}),
            "n_merged": len(merged),
        }
        return trace, merged, None

    def run(self, question: str, top_k: int = 5) -> dict:
        """Return a V1-compatible record plus the V2 decomposition/retrieval trace."""
        trace, merged, error = self.gather_evidence(question, top_k)
        if error:
            return {**self._empty_record(question), **trace, "retrieved_passages": merged,
                    "status": "error", "error": error}
        inner = RAGPipelineV1(_FixedRetriever(merged), self.generator, self.prompt_builder)
        record = inner.run(question, top_k=max(1, len(merged)))
        return {**record, **trace}

    @staticmethod
    def _empty_record(question: str) -> dict:
        return {"question": question, "retrieved_passages": [], "prompt": "", "answer": "",
                "citations": [], "raw_response": "", "generation_metadata": None,
                "status": "success", "error": None}
