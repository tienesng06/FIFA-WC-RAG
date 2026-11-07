"""Unit tests for Generator parsing, retries, and failure records."""

import json
from types import SimpleNamespace

import httpx
import openai
import pytest

from scripts.run_rag import select_generator_params
from src.generation.generator import GenerationError, Generator
from src.generation.prompt_builder import PromptBuilder
from src.generation.rag_pipeline import RAGPipelineV1


REQUEST = httpx.Request("POST", "https://api.example.test/v1/chat/completions")
PASSAGES = [{"chunk_id": "c1", "doc_id": "d1", "text": "Argentina won.", "score": 1.0}]


def response(content, finish_reason="stop", prompt_tokens=100, completion_tokens=20):
    return SimpleNamespace(
        model="test-model-2026",
        system_fingerprint="fp_1",
        usage=SimpleNamespace(prompt_tokens=prompt_tokens, completion_tokens=completion_tokens),
        choices=[SimpleNamespace(
            finish_reason=finish_reason,
            message=SimpleNamespace(content=content),
        )],
    )


class FakeClient:
    """Return or raise the queued outcomes in order and record requests."""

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


def make_generator(outcomes, **kwargs):
    client = FakeClient(outcomes)
    sleeps = []
    params = {"model": "test-model", "api_key_env": "UNUSED", "max_retries": 2}
    params.update(kwargs)
    generator = Generator(client=client, sleep=sleeps.append, **params)
    return generator, client, sleeps


def valid(answer="Argentina won [c1].", citations=("c1",)):
    return json.dumps({"answer": answer, "citations": list(citations)})


def test_valid_response_is_parsed_with_usage_and_cost():
    generator, client, _ = make_generator(
        [response(valid())], price_in_per_m=1.0, price_out_per_m=2.0,
    )
    result = generator.generate("prompt", PASSAGES)

    assert result["answer"] == "Argentina won [c1]."
    assert result["citations"] == ["c1"]
    assert result["raw_response"] == valid()
    meta = result["metadata"]
    assert meta["attempts"] == 1
    assert meta["response_model"] == "test-model-2026"
    assert meta["usage"] == {"prompt_tokens": 100, "completion_tokens": 20}
    assert meta["cost_usd"] == pytest.approx((100 * 1.0 + 20 * 2.0) / 1_000_000)
    assert client.requests[0]["response_format"] == {"type": "json_object"}


def test_null_temperature_and_seed_are_not_sent():
    generator, client, _ = make_generator([response(valid())])
    generator.generate("prompt", PASSAGES)
    assert "temperature" not in client.requests[0]
    assert "seed" not in client.requests[0]

    generator, client, _ = make_generator([response(valid())], temperature=0.0, seed=7)
    generator.generate("prompt", PASSAGES)
    assert client.requests[0]["temperature"] == 0.0
    assert client.requests[0]["seed"] == 7


@pytest.mark.parametrize("content", [
    "not json",
    "[]",
    json.dumps({"answer": "", "citations": []}),
    json.dumps({"answer": "x"}),
    json.dumps({"answer": "x", "citations": "c1"}),
    json.dumps({"answer": "x", "citations": [1]}),
    "",
])
def test_malformed_output_is_rejected(content):
    with pytest.raises(ValueError):
        Generator.parse(content)


def test_malformed_output_is_retried_then_succeeds():
    generator, client, sleeps = make_generator([response("oops"), response(valid())])
    result = generator.generate("prompt", PASSAGES)

    assert result["citations"] == ["c1"]
    assert result["metadata"]["attempts"] == 2
    assert len(result["metadata"]["attempt_errors"]) == 1
    assert result["metadata"]["usage"]["prompt_tokens"] == 200
    assert sleeps == []


def test_malformed_output_exhausts_bounded_retries():
    generator, client, _ = make_generator([response("bad")] * 3)
    with pytest.raises(GenerationError) as info:
        generator.generate("prompt", PASSAGES)

    assert len(client.requests) == 3
    assert info.value.raw_response == "bad"
    assert info.value.metadata["attempts"] == 3
    assert "Malformed output" in str(info.value)


def test_truncated_output_is_treated_as_malformed():
    generator, _, _ = make_generator(
        [response(valid(), finish_reason="length")], max_retries=0,
    )
    with pytest.raises(GenerationError, match="truncated"):
        generator.generate("prompt", PASSAGES)


def test_transient_errors_are_retried_with_backoff():
    generator, client, sleeps = make_generator([
        openai.APITimeoutError(request=REQUEST),
        openai.APIConnectionError(request=REQUEST),
        response(valid()),
    ])
    result = generator.generate("prompt", PASSAGES)

    assert result["metadata"]["attempts"] == 3
    assert sleeps == [1, 2]


def test_transient_errors_exhaust_bounded_retries():
    generator, client, _ = make_generator(
        [openai.APITimeoutError(request=REQUEST)] * 3,
    )
    with pytest.raises(GenerationError, match="retries exhausted"):
        generator.generate("prompt", PASSAGES)
    assert len(client.requests) == 3


def test_non_retryable_api_error_fails_immediately():
    error = openai.AuthenticationError(
        "bad key", response=httpx.Response(401, request=REQUEST), body=None,
    )
    generator, client, _ = make_generator([error, response(valid())])
    with pytest.raises(GenerationError, match="Non-retryable"):
        generator.generate("prompt", PASSAGES)
    assert len(client.requests) == 1


def test_missing_api_key_fails_at_construction(monkeypatch):
    monkeypatch.delenv("RAG_TEST_MISSING_KEY", raising=False)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *args, **kwargs: False)
    with pytest.raises(ValueError, match="RAG_TEST_MISSING_KEY"):
        Generator(model="m", api_key_env="RAG_TEST_MISSING_KEY")


class FakeRetriever:
    def retrieve(self, question, top_k=5):
        return list(PASSAGES)


def test_pipeline_keeps_raw_response_and_metadata_on_generation_failure():
    generator, _, _ = make_generator([response("bad")], max_retries=0)
    pipeline = RAGPipelineV1(FakeRetriever(), generator, PromptBuilder())
    record = pipeline.run("Who won?")

    assert record["status"] == "error"
    assert record["error"].startswith("GenerationError")
    assert record["raw_response"] == "bad"
    assert record["generation_metadata"]["attempts"] == 1


def test_pipeline_rejects_citation_that_was_not_retrieved():
    generator, _, _ = make_generator([response(valid("X [c9].", ["c9"]))])
    pipeline = RAGPipelineV1(FakeRetriever(), generator, PromptBuilder())
    record = pipeline.run("Who won?")

    assert record["status"] == "error"
    assert "not retrieved" in record["error"]
    assert record["generation_metadata"]["attempts"] == 1


def test_pipeline_success_record_includes_generation_metadata():
    generator, _, _ = make_generator([response(valid())])
    pipeline = RAGPipelineV1(FakeRetriever(), generator, PromptBuilder())
    record = pipeline.run("Who won?")

    assert record["status"] == "success"
    assert record["citations"] == ["c1"]
    assert record["generation_metadata"]["response_model"] == "test-model-2026"


CONFIG = {
    "timeout_s": 60,
    "max_retries": 2,
    "output_mode": "json_object",
    "models": {
        "a": {"provider": "openai", "model": "model-a", "api_key_env": "A_KEY"},
        "b": {"provider": "deepseek", "model": "model-b", "api_key_env": "B_KEY",
              "max_retries": 5},
    },
}


def test_select_generator_params_merges_shared_settings():
    params, key = select_generator_params(CONFIG, "a", required=True)
    assert key == "a"
    assert params == {
        "timeout_s": 60, "max_retries": 2, "output_mode": "json_object",
        "provider": "openai", "model": "model-a", "api_key_env": "A_KEY",
    }
    params, _ = select_generator_params(CONFIG, "b", required=True)
    assert params["max_retries"] == 5


def test_select_generator_params_requires_choice_for_multiple_models():
    with pytest.raises(ValueError, match="--model"):
        select_generator_params(CONFIG, None, required=True)
    with pytest.raises(ValueError, match="Unknown model"):
        select_generator_params(CONFIG, "c", required=True)
    assert select_generator_params(CONFIG, None, required=False) == ({}, None)


def test_select_generator_params_accepts_legacy_generator_mapping():
    params, key = select_generator_params({"generator": {"model": "m"}}, None, required=True)
    assert params == {"model": "m"} and key is None
