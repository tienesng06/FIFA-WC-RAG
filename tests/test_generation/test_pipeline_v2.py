"""Tests for RAGPipelineV2 orchestration and the V1/V2 runner (Member B).

The decomposer and generator are stubs: these tests cover orchestration only
(per-query retrieval, deduplication, evidence trace, citation validation,
failure paths), not query_decomposer.py.
"""

import json
from datetime import datetime

import pytest

import scripts.run_rag as run_rag
from src.generation.prompt_builder import PromptBuilder
from src.generation.rag_pipeline_v2 import (
    DecompositionError, RAGPipelineV2, merge_passages, normalise_decomposition,
)
from src.utils.io_utils import corpus_paths


def passage(cid, score=1.0):
    return {"chunk_id": cid, "doc_id": cid.split("_")[0], "text": f"text of {cid}", "score": score}


class MapRetriever:
    """Return a fixed ranking per query; record every call."""

    def __init__(self, rankings: dict[str, list[str]]):
        self.rankings = rankings
        self.calls = []

    def retrieve(self, query, top_k=5):
        self.calls.append((query, top_k))
        return [passage(c, 10.0 - i) for i, c in enumerate(self.rankings.get(query, [])[:top_k])]


class StubDecomposer:
    def __init__(self, output=None, exc=None):
        self.output, self.exc, self.calls = output, exc, []

    def decompose(self, question):
        self.calls.append(question)
        if self.exc:
            raise self.exc
        return self.output


class StubGenerator:
    def __init__(self, answer="A [a_1] and B [b_1].", citations=("a_1", "b_1")):
        self.answer, self.citations, self.passages = answer, list(citations), None

    def generate(self, prompt, passages):
        self.passages = passages
        return {"answer": self.answer, "citations": self.citations, "raw_response": "{}",
                "metadata": {"cost_usd": 0.001}}


Q = "Who won in A and B?"
RANKINGS = {Q: ["x_1", "a_1"], "Who won A?": ["a_1", "a_2"], "Who won B?": ["b_1", "a_1"]}


def make(decomposer_output=None, exc=None, generator=None, **kwargs):
    retriever = MapRetriever(RANKINGS)
    pipe = RAGPipelineV2(retriever, generator or StubGenerator(), PromptBuilder(),
                         StubDecomposer(decomposer_output, exc), **kwargs)
    return pipe, retriever


# --- merge / dedupe -----------------------------------------------------------

def test_merge_round_robin_dedupes_and_traces():
    merged = merge_passages([[passage("x"), passage("a")], [passage("a"), passage("b")], [passage("c")]])
    assert [p["chunk_id"] for p in merged] == ["x", "a", "c", "b"]
    a = merged[1]
    assert [(h["query_index"], h["rank"]) for h in a["retrieved_by"]] == [(1, 1), (0, 2)]
    assert merge_passages([[passage("x"), passage("a")], [passage("b")]], max_evidence=2)[-1]["chunk_id"] == "b"


def test_merge_empty():
    assert merge_passages([]) == [] and merge_passages([[], []]) == []


# --- decomposition contract ---------------------------------------------------

def test_normalise_accepts_list_and_dedupes():
    out = normalise_decomposition([" Who won A? ", "who won  a?", "Who won B?"], 4)
    assert out["sub_questions"] == ["Who won A?", "Who won B?"]


@pytest.mark.parametrize("bad", [None, "text", {"sub_questions": []}, {"sub_questions": "q"},
                                 {"sub_questions": ["ok", ""]}, {"sub_questions": ["a", 3]},
                                 {"subs": ["a"]}])
def test_normalise_rejects_malformed(bad):
    with pytest.raises(DecompositionError):
        normalise_decomposition(bad, 4)


def test_normalise_rejects_too_many():
    with pytest.raises(DecompositionError, match="maximum is 2"):
        normalise_decomposition(["a", "b", "c"], 2)


# --- pipeline -----------------------------------------------------------------

def test_run_retrieves_per_query_and_merges():
    gen = StubGenerator()
    pipe, retriever = make({"sub_questions": ["Who won A?", "Who won B?"],
                            "metadata": {"cost_usd": 0.0002}}, generator=gen)
    record = pipe.run(Q, top_k=2)

    assert record["status"] == "success", record["error"]
    assert retriever.calls == [(Q, 2), ("Who won A?", 2), ("Who won B?", 2)]
    assert [q["is_original"] for q in record["retrieval_queries"]] == [True, False, False]
    ids = [p["chunk_id"] for p in record["retrieved_passages"]]
    assert ids == ["x_1", "a_1", "b_1", "a_2"]
    assert len(ids) == len(set(ids))
    assert record["evidence_stats"] == {"n_queries": 3, "n_retrieved": 6, "n_unique": 4, "n_merged": 4}
    a1 = record["retrieved_passages"][1]
    assert {h["query_index"] for h in a1["retrieved_by"]} == {0, 1, 2}
    assert record["sub_question_retrievals"][2]["passages"][0] == {
        "chunk_id": "b_1", "doc_id": "b", "rank": 1, "score": 10.0}
    assert [p["chunk_id"] for p in gen.passages] == ids
    # Same V1 prompt, built from the original question over merged evidence.
    assert "QUESTION:\nWho won in A and B?" in record["prompt"]
    assert record["citations"] == ["a_1", "b_1"]
    assert record["decomposition"]["metadata"] == {"cost_usd": 0.0002}
    assert record["pipeline"] == "v2" and record["pipeline_version"] == RAGPipelineV2.VERSION


def test_run_without_original_question():
    pipe, retriever = make(["Who won A?", "Who won B?"], include_original_question=False)
    pipe.run(Q, top_k=2)
    assert [c[0] for c in retriever.calls] == ["Who won A?", "Who won B?"]


def test_sub_question_equal_to_original_is_not_retrieved_twice():
    pipe, retriever = make([Q.upper(), "Who won A?"])
    pipe.run(Q, top_k=2)
    assert [c[0] for c in retriever.calls] == [Q, "Who won A?"]


def test_max_evidence_caps_merged_passages():
    pipe, _ = make(["Who won A?", "Who won B?"], max_evidence=3,
                   generator=StubGenerator("A [a_1].", ["a_1"]))
    record = pipe.run(Q, top_k=2)
    assert [p["chunk_id"] for p in record["retrieved_passages"]] == ["x_1", "a_1", "b_1"]
    assert record["evidence_stats"]["n_merged"] == 3


def test_citation_outside_merged_evidence_is_an_error():
    pipe, _ = make(["Who won A?"], generator=StubGenerator("Z [z_9].", ["z_9"]))
    record = pipe.run(Q, top_k=2)
    assert record["status"] == "error" and "not retrieved" in record["error"]
    assert record["decomposition"]["sub_questions"] == ["Who won A?"]


@pytest.mark.parametrize("kwargs", [{"exc": RuntimeError("api down")}, {"decomposer_output": {"sub_questions": []}}])
def test_decomposition_failure_falls_back_to_original(kwargs):
    gen = StubGenerator("A [a_1].", ["a_1"])
    pipe, retriever = make(generator=gen, **kwargs)
    record = pipe.run(Q, top_k=2)
    assert record["status"] == "success"
    assert record["decomposition"]["status"] == "fallback"
    assert record["decomposition"]["error"]
    assert retriever.calls == [(Q, 2)]


def test_decomposition_failure_policy_error_skips_generation():
    gen = StubGenerator()
    pipe, retriever = make(exc=RuntimeError("api down"), generator=gen, on_decomposition_failure="error")
    record = pipe.run(Q)
    assert record["status"] == "error" and "Decomposition failed" in record["error"]
    assert retriever.calls == [] and gen.passages is None


def test_decomposer_error_keeps_raw_response():
    exc = ValueError("bad json")
    exc.raw_response, exc.metadata = "not json", {"attempts": 2}
    pipe, _ = make(exc=exc, generator=StubGenerator("A [a_1].", ["a_1"]))
    d = pipe.run(Q)["decomposition"]
    assert d["raw_response"] == "not json" and d["metadata"] == {"attempts": 2}


def test_decomposer_reported_fallback_is_kept():
    pipe, _ = make({"sub_questions": [Q], "status": "fallback", "error": "parse failed"},
                   generator=StubGenerator("A [a_1].", ["a_1"]))
    d = pipe.run(Q)["decomposition"]
    assert (d["status"], d["error"]) == ("fallback", "parse failed")


def test_retriever_failure_is_recorded():
    class Broken:
        def retrieve(self, q, top_k=5):
            raise OSError("index missing")
    pipe = RAGPipelineV2(Broken(), StubGenerator(), PromptBuilder(), StubDecomposer(["Who won A?"]))
    record = pipe.run(Q)
    assert record["status"] == "error" and "OSError" in record["error"]


def test_no_evidence_abstains_without_generation():
    gen = StubGenerator()
    pipe = RAGPipelineV2(MapRetriever({}), gen, PromptBuilder(), StubDecomposer(["Who won A?"]))
    record = pipe.run(Q)
    assert record["answer"] == PromptBuilder.ABSTENTION and gen.passages is None


@pytest.mark.parametrize("kwargs", [{"max_sub_questions": 0}, {"max_evidence": 0},
                                    {"on_decomposition_failure": "ignore"}])
def test_invalid_settings(kwargs):
    with pytest.raises(ValueError):
        RAGPipelineV2(MapRetriever({}), None, PromptBuilder(), StubDecomposer([]), **kwargs)


@pytest.mark.parametrize("args", [("", 5), (Q, 0)])
def test_invalid_run_args(args):
    pipe, _ = make(["Who won A?"])
    with pytest.raises(ValueError):
        pipe.run(*args)


# --- runner -------------------------------------------------------------------

def test_make_run_id_keeps_v1_format():
    t = datetime(2026, 11, 8, 10, 0, 0)
    assert run_rag.make_run_id(t, "v1", "v1", "bm25", 5) == "20261108-100000_v1_bm25_k5"
    assert run_rag.make_run_id(t, "v1", "v2", "bm25", 5) == "20261108-100000_v1-on-v2_bm25_k5"
    assert run_rag.make_run_id(t, "v2", "v2", "dense", 5) == "20261108-100000_v2-on-v2_dense_k5"


def test_v2_config_inherits_v1_settings(tmp_path, monkeypatch):
    (tmp_path / "configs").mkdir()
    (tmp_path / "configs/rag_v1.yaml").write_text(
        "retriever: bm25\ntop_k: 5\nmodels:\n  a: {model: m-a, api_key_env: K}\n")
    (tmp_path / "configs/rag_v2.yaml").write_text(
        "top_k: 3\nmodels:\n  b: {model: m-b, api_key_env: K}\nv2: {max_sub_questions: 3}\n")
    monkeypatch.setattr(run_rag, "PROJECT_ROOT", tmp_path)
    config, files = run_rag.load_run_config("v2", None)
    assert config["retriever"] == "bm25" and config["top_k"] == 3
    assert set(config["models"]) == {"a", "b"} and config["v2"] == {"max_sub_questions": 3}
    assert files == ["configs/rag_v1.yaml", "configs/rag_v2.yaml"]
    assert run_rag.load_run_config("v1", None)[0]["top_k"] == 5


def test_missing_decomposer_module_gives_clear_error():
    with pytest.raises(SystemExit, match="Member A"):
        run_rag.load_decomposer({"decomposition": {"class": "src.generation.no_such_module:X"}}, dry_run=False)


def test_load_decomposer_instantiates_class_with_params():
    decomposer, target = run_rag.load_decomposer(
        {"decomposition": {"class": "tests.test_generation.test_pipeline_v2:StubDecomposer",
                           "params": {"output": ["q"]}}}, dry_run=False)
    assert isinstance(decomposer, StubDecomposer) and decomposer.output == ["q"]
    assert target.endswith(":StubDecomposer")


@pytest.mark.skipif(not corpus_paths("v1")["chunks"].exists(), reason="local corpus v1 not built")
def test_v2_dry_run_writes_trace(tmp_path, monkeypatch):
    benchmark = tmp_path / "benchmark/v2/questions.json"
    benchmark.parent.mkdir(parents=True)
    benchmark.write_text(json.dumps([{"id": "t1", "question": Q, "question_type": "multi_document"}]))
    configs = tmp_path / "configs"
    configs.mkdir()
    (configs / "rag_v1.yaml").write_text("retriever: bm25\ntop_k: 2\n")
    (configs / "rag_v2.yaml").write_text("")
    (configs / "retrieval.yaml").write_text("")
    monkeypatch.setattr(run_rag, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(run_rag, "load_retriever", lambda *a: MapRetriever(RANKINGS))

    assert run_rag.main(["--pipeline", "v2", "--dry-run"]) == 0
    [run_dir] = list((tmp_path / "outputs/logs").iterdir())
    assert run_dir.name.endswith("_v2-on-v2_bm25_k2")
    manifest = json.loads((run_dir / "run_manifest.json").read_text())
    assert manifest["run_id"] == run_dir.name and manifest["pipeline"] == "v2"
    [record] = [json.loads(line) for line in (run_dir / "predictions.jsonl").open()]
    assert record["status"] == "dry_run"
    assert record["decomposition"]["status"] == "dry_run"
    assert [p["chunk_id"] for p in record["retrieved_passages"]] == ["x_1", "a_1"]
    assert record["run_metadata"]["pipeline_settings"]["pipeline_version"] == RAGPipelineV2.VERSION
    assert record["run_metadata"]["benchmark_path"] == "benchmark/v2/questions.json"
