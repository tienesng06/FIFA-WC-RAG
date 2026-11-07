"""Call an OpenAI-compatible chat API and parse a structured answer.

The prompt asks for a JSON object with "answer" and "citations". This module
only checks that shape; RAGPipelineV1 validates the cited IDs against the
retrieved passages. Failures raise GenerationError, which carries the last raw
response and the per-attempt log so the pipeline can keep them in its record.
"""

import json
import os
import time
from typing import Any, Callable, Dict, List


class GenerationError(Exception):
    """Generation failed after the allowed attempts, or could not be retried."""

    def __init__(self, message: str, raw_response: str = "", metadata: dict | None = None):
        super().__init__(message)
        self.raw_response = raw_response
        self.metadata = metadata


class Generator:
    """Wrap one chat model with bounded retries and strict output parsing."""

    def __init__(
        self,
        model: str,
        api_key_env: str,
        provider: str = "openai",
        base_url: str | None = None,
        temperature: float | None = None,
        seed: int | None = None,
        timeout_s: float = 60,
        max_retries: int = 2,
        output_mode: str = "json_object",
        price_in_per_m: float | None = None,
        price_out_per_m: float | None = None,
        client: Any = None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        if not isinstance(model, str) or not model.strip():
            raise ValueError("model must be a non-empty string.")
        if type(max_retries) is not int or max_retries < 0:
            raise ValueError("max_retries must be a non-negative integer.")
        if output_mode not in ("json_object", "text"):
            raise ValueError("output_mode must be json_object or text.")

        self.provider = provider
        self.model_name = model
        self.base_url = base_url
        self.temperature = temperature
        self.seed = seed
        self.timeout_s = timeout_s
        self.max_retries = max_retries
        self.output_mode = output_mode
        self.price_in_per_m = price_in_per_m
        self.price_out_per_m = price_out_per_m
        self._sleep = sleep
        self._client = client if client is not None else self._make_client(api_key_env)

    def _make_client(self, api_key_env: str):
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass
        api_key = os.environ.get(api_key_env)
        if not api_key:
            raise ValueError(
                f"Environment variable {api_key_env} is not set; add it to .env "
                "(see .env.example)."
            )
        from openai import OpenAI
        # Retries are handled here so every attempt is counted and logged.
        return OpenAI(
            api_key=api_key, base_url=self.base_url,
            timeout=self.timeout_s, max_retries=0,
        )

    def _request(self, prompt: str) -> dict:
        request = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": prompt}],
        }
        if self.output_mode == "json_object":
            request["response_format"] = {"type": "json_object"}
        # null in the config means "do not send"; the provider default applies.
        if self.temperature is not None:
            request["temperature"] = self.temperature
        if self.seed is not None:
            request["seed"] = self.seed
        return request

    @staticmethod
    def parse(raw_response: str) -> tuple[str, List[str]]:
        """Return (answer, citations) or raise ValueError on malformed output."""
        data = json.loads(raw_response)
        if not isinstance(data, dict):
            raise ValueError("Model output must be a JSON object.")
        answer = data.get("answer")
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError('Model output needs a non-empty string "answer".')
        citations = data.get("citations")
        if not isinstance(citations, list) or not all(
            isinstance(citation, str) and citation.strip() for citation in citations
        ):
            raise ValueError('Model output "citations" must be a list of ID strings.')
        return answer, citations

    def _cost(self, usage: dict) -> float | None:
        if self.price_in_per_m is None or self.price_out_per_m is None:
            return None
        return (
            usage["prompt_tokens"] * self.price_in_per_m
            + usage["completion_tokens"] * self.price_out_per_m
        ) / 1_000_000

    def generate(
        self,
        prompt: str,
        passages: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Return dict with keys: answer, citations, raw_response, metadata.

        ``passages`` is accepted for the shared interface; citation IDs are
        validated by the pipeline, not here.
        """
        import openai

        transient = (
            openai.APITimeoutError, openai.APIConnectionError,
            openai.RateLimitError, openai.InternalServerError,
        )
        request = self._request(prompt)
        usage = {"prompt_tokens": 0, "completion_tokens": 0}
        metadata = {
            "provider": self.provider,
            "response_model": None,
            "finish_reason": None,
            "system_fingerprint": None,
            "attempts": 0,
            "attempt_errors": [],
            "usage": usage,
            "cost_usd": None,
        }
        raw_response = ""

        for attempt in range(1, self.max_retries + 2):
            metadata["attempts"] = attempt
            retries_left = attempt <= self.max_retries
            try:
                response = self._client.chat.completions.create(**request)
            except transient as exc:
                error = f"{type(exc).__name__}: {exc}"
                metadata["attempt_errors"].append({"attempt": attempt, "error": error})
                if retries_left:
                    self._sleep(min(2 ** (attempt - 1), 8))
                    continue
                raise GenerationError(
                    f"API retries exhausted after {attempt} attempts: {error}",
                    raw_response, metadata,
                ) from exc
            except openai.OpenAIError as exc:
                error = f"{type(exc).__name__}: {exc}"
                metadata["attempt_errors"].append({"attempt": attempt, "error": error})
                raise GenerationError(
                    f"Non-retryable API error: {error}", raw_response, metadata,
                ) from exc

            if response.usage is not None:
                usage["prompt_tokens"] += response.usage.prompt_tokens or 0
                usage["completion_tokens"] += response.usage.completion_tokens or 0
            metadata["cost_usd"] = self._cost(usage)
            metadata["response_model"] = response.model
            metadata["system_fingerprint"] = getattr(response, "system_fingerprint", None)
            choice = response.choices[0] if response.choices else None
            metadata["finish_reason"] = choice.finish_reason if choice else None
            raw_response = (choice.message.content if choice else None) or ""

            try:
                if metadata["finish_reason"] == "length":
                    raise ValueError("Model output was truncated (finish_reason=length).")
                answer, citations = self.parse(raw_response)
            except ValueError as exc:
                error = f"Malformed output: {exc}"
                metadata["attempt_errors"].append({"attempt": attempt, "error": error})
                if retries_left:
                    continue
                raise GenerationError(
                    f"{error} (after {attempt} attempts)", raw_response, metadata,
                ) from exc

            return {
                "answer": answer,
                "citations": citations,
                "raw_response": raw_response,
                "metadata": metadata,
            }
