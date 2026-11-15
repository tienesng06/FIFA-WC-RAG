import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import openai
import pytest
import yaml

from src.generation.query_decomposer import DecompositionError, QueryDecomposer


class FakeClient:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **request):
        self.requests.append(request)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def reply(content, finish_reason="stop"):
    return SimpleNamespace(
        model="fake-model",
        usage=SimpleNamespace(prompt_tokens=100, completion_tokens=20),
        choices=[SimpleNamespace(
            finish_reason=finish_reason,
            message=SimpleNamespace(content=content),
        )],
    )


def make_decomposer(outcomes, **kwargs):
    client = FakeClient(outcomes)
    sleeps = []
    params = {"model": "fake-model", "api_key_env": "UNUSED", "max_retries": 2}
    params.update(kwargs)
    decomposer = QueryDecomposer(client=client, sleep=sleeps.append, **params)
    return decomposer, client, sleeps


VALID = json.dumps({"sub_questions": ["Who hosted the 2002 FIFA World Cup?"]})
REQUEST = httpx.Request("POST", "https://example.test/chat/completions")


def test_success_has_runner_contract_and_usage():
    decomposer, client, _ = make_decomposer(
        [reply(VALID)], temperature=0.0, price_in_per_m=1.0, price_out_per_m=2.0,
    )
    result = decomposer.decompose("Who hosted the 2002 FIFA World Cup?")
    assert result["sub_questions"] == json.loads(VALID)["sub_questions"]
    assert result["status"] == "success" and result["error"] is None
    assert result["raw_response"] == VALID
    assert result["metadata"]["cost_usd"] == pytest.approx(0.00014)
    assert client.requests[0]["response_format"] == {"type": "json_object"}
    assert client.requests[0]["temperature"] == 0.0


@pytest.mark.parametrize("raw", [
    "not JSON", "[]", "{}", '{"sub_questions": []}',
    '{"sub_questions": "Q?"}', '{"sub_questions": [1]}',
    '{"sub_questions": [" "]}', '{"sub_questions": ["Q?", "q?"]}',
    '{"sub_questions": ["Q?"], "answer": "invented"}',
    json.dumps({"sub_questions": [f"Q{i}?" for i in range(5)]}),
])
def test_malformed_output_exhausts_bounded_attempts(raw):
    decomposer, client, _ = make_decomposer([reply(raw)] * 3)
    with pytest.raises(DecompositionError) as info:
        decomposer.decompose("Question?")
    assert len(client.requests) == 3
    assert info.value.raw_response == raw
    assert info.value.metadata["attempts"] == 3
    assert len(info.value.metadata["attempt_errors"]) == 3


def test_malformed_then_valid_counts_both_responses():
    decomposer, client, sleeps = make_decomposer([reply("bad"), reply(VALID)])
    result = decomposer.decompose("Question?")
    assert result["metadata"]["usage"]["prompt_tokens"] == 200
    assert result["metadata"]["attempts"] == len(client.requests) == 2
    assert sleeps == []


def test_transient_error_retries_with_backoff():
    decomposer, client, sleeps = make_decomposer([
        openai.APITimeoutError(request=REQUEST), reply(VALID),
    ])
    assert decomposer.decompose("Question?")["status"] == "success"
    assert len(client.requests) == 2 and sleeps == [1]


def test_authentication_error_is_not_retried():
    error = openai.AuthenticationError(
        "bad key", response=httpx.Response(401, request=REQUEST), body=None,
    )
    decomposer, client, _ = make_decomposer([error])
    with pytest.raises(DecompositionError, match="Non-retryable"):
        decomposer.decompose("Question?")
    assert len(client.requests) == 1


def test_truncated_response_is_not_accepted():
    decomposer, _, _ = make_decomposer([reply(VALID, "length")], max_retries=0)
    with pytest.raises(DecompositionError, match="truncated"):
        decomposer.decompose("Question?")


@pytest.mark.parametrize("question", [None, "", "   ", 42])
def test_invalid_question_does_not_call_api(question):
    decomposer, client, _ = make_decomposer([])
    with pytest.raises(ValueError):
        decomposer.decompose(question)
    assert client.requests == []


@pytest.mark.parametrize("limit", [0, -1, True])
def test_invalid_question_limit_is_rejected(limit):
    with pytest.raises(ValueError, match="max_sub_questions"):
        make_decomposer([], max_sub_questions=limit)


def test_four_questions_are_kept_and_trimmed():
    raw = json.dumps({"sub_questions": [f" Q{i}? " for i in range(4)]})
    decomposer, _, _ = make_decomposer([reply(raw)])
    assert decomposer.decompose("Question?")["sub_questions"] == [
        f"Q{i}?" for i in range(4)
    ]


def test_v2_config_matches_handoff_and_can_construct_decomposer():
    root = Path(__file__).resolve().parents[2]
    config = yaml.safe_load(
        (root / "configs/rag_v2.yaml").read_text(encoding="utf-8")
    )
    params = config["decomposition"]["params"]
    assert params["max_sub_questions"] == config["v2"]["max_sub_questions"] == 4
    assert config["v2"]["on_decomposition_failure"] == "fallback"
    assert config["v2"]["include_original_question"] is True
    assert config["v2"]["max_evidence"] is None
    decomposer = QueryDecomposer(client=FakeClient([reply(VALID)]), **params)
    assert decomposer.decompose("Question?")["status"] == "success"


@pytest.mark.parametrize("policy", ["fallback", "error"])
def test_real_decomposer_failure_is_handled_by_b_pipeline(policy):
    from src.generation.prompt_builder import PromptBuilder
    from src.generation.rag_pipeline_v2 import RAGPipelineV2

    class EmptyRetriever:
        def __init__(self):
            self.calls = []

        def retrieve(self, query, top_k=5):
            self.calls.append(query)
            return []

    decomposer, _, _ = make_decomposer([reply("bad JSON")] * 3)
    retriever = EmptyRetriever()
    pipeline = RAGPipelineV2(
        retriever,
        None,
        PromptBuilder(),
        decomposer,
        on_decomposition_failure=policy,
    )
    record = pipeline.run("Question?")
    trace = record["decomposition"]
    assert trace["raw_response"] == "bad JSON"
    assert trace["metadata"]["attempts"] == 3

    if policy == "fallback":
        assert trace["status"] == "fallback"
        assert retriever.calls == ["Question?"]
        assert record["answer"] == PromptBuilder.ABSTENTION
    else:
        assert record["status"] == "error"
        assert retriever.calls == []


def test_runner_config_and_actual_v2_pipeline_use_a_decomposer(monkeypatch):
    from scripts.run_rag import (
        load_decomposer,
        load_run_config,
        select_generator_params,
    )
    from src.generation.generator import Generator
    from src.generation.prompt_builder import PromptBuilder
    from src.generation.rag_pipeline_v2 import RAGPipelineV2

    queries = [
        "Who hosted the 2002 FIFA World Cup?",
        "Who hosted the 2014 FIFA World Cup?",
    ]
    raw = json.dumps({"sub_questions": queries})
    monkeypatch.setattr(
        Generator,
        "_make_client",
        lambda self, key: FakeClient([reply(raw)]),
    )
    config, _ = load_run_config("v2", None)
    decomposer, target = load_decomposer(config, dry_run=False)
    assert target == "src.generation.query_decomposer:QueryDecomposer"

    params, _ = select_generator_params(config, "dsv4flash", required=True)
    answer = json.dumps({
        "answer": "South Korea and Japan [c1]; Brazil [c2].",
        "citations": ["c1", "c2"],
    })
    generator = Generator(client=FakeClient([reply(answer)]), **params)

    class Retriever:
        def retrieve(self, query, top_k=5):
            if query == queries[0]:
                return [{
                    "chunk_id": "c1",
                    "doc_id": "2002",
                    "text": "Hosts: South Korea and Japan.",
                    "score": 1.0,
                }]
            if query == queries[1]:
                return [{
                    "chunk_id": "c2",
                    "doc_id": "2014",
                    "text": "Host: Brazil.",
                    "score": 1.0,
                }]
            return []

    pipeline = RAGPipelineV2(
        Retriever(), generator, PromptBuilder(), decomposer, **config["v2"]
    )
    record = pipeline.run(
        "Which countries hosted the 2002 and 2014 FIFA World Cups?"
    )
    assert record["status"] == "success", record["error"]
    assert record["decomposition"]["sub_questions"] == queries
    assert record["citations"] == ["c1", "c2"]
    assert record["evidence_stats"]["n_queries"] == 3
    assert all(
        passage["retrieved_by"] for passage in record["retrieved_passages"]
    )

def test_prompt_names_the_key_the_parser_requires():
    decomposer, _, _ = make_decomposer([])
    prompt = decomposer.build_prompt("Who won in 1998 and 2010?")
    assert "exactly one key: sub_questions." in prompt
    assert decomposer.parse_sub_questions(VALID) == json.loads(VALID)["sub_questions"]
