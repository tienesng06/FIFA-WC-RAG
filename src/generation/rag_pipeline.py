"""Compose a retriever, prompt builder, and generator for RAG V1."""

import re

from src.generation.prompt_builder import PromptBuilder


class RAGPipelineV1:
    """Run one question and keep an explicit record of component failures."""

    def __init__(self, retriever, generator, prompt_builder):
        self.retriever = retriever
        self.generator = generator
        self.prompt_builder = prompt_builder

    def run(self, question: str, top_k: int = 5) -> dict:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be a non-empty string.")
        if type(top_k) is not int or top_k <= 0:
            raise ValueError("top_k must be a positive integer.")

        record = {
            "question": question,
            "retrieved_passages": [],
            "prompt": "",
            "answer": "",
            "citations": [],
            "raw_response": "",
            "generation_metadata": None,
            "status": "success",
            "error": None,
        }

        try:
            passages = self.retriever.retrieve(question, top_k=top_k)
            if not isinstance(passages, list):
                raise TypeError("Retriever must return a list of passages.")
            record["retrieved_passages"] = passages
            record["prompt"] = self.prompt_builder.build(question, passages)

            if not passages:
                record["answer"] = PromptBuilder.ABSTENTION
                return record

            generated = self.generator.generate(record["prompt"], passages)
            if not isinstance(generated, dict):
                raise TypeError(
                    "Generator.generate() must return a dictionary with "
                    "answer, citations, and raw_response; check its implementation."
                )
            record["generation_metadata"] = generated.get("metadata")

            raw_response = generated.get("raw_response")
            if not isinstance(raw_response, str):
                raise TypeError("Generator raw_response must be a string.")
            record["raw_response"] = raw_response

            answer = generated.get("answer")
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("Generator answer must be a non-empty string.")
            record["answer"] = answer.strip()

            citations = generated.get("citations")
            if not isinstance(citations, list) or not all(
                isinstance(citation, str) and citation.strip()
                for citation in citations
            ):
                raise TypeError("Generator citations must be a list of ID strings.")
            record["citations"] = list(citations)

            allowed_ids = {passage["chunk_id"] for passage in passages}
            inline_ids = set(re.findall(r"\[([^\[\]\r\n]+)\]", record["answer"]))
            invalid_ids = (set(citations) | inline_ids) - allowed_ids
            if invalid_ids:
                raise ValueError(f"Citations were not retrieved: {sorted(invalid_ids)}")
            if inline_ids - set(citations):
                raise ValueError("Inline citations are missing from the citations array.")
            if record["answer"] == PromptBuilder.ABSTENTION:
                if citations:
                    raise ValueError("An abstention must have an empty citations array.")
            elif not citations:
                raise ValueError("A factual answer must include supporting citations.")

        except Exception as exc:
            # GenerationError keeps the malformed output and attempt log.
            if getattr(exc, "raw_response", None):
                record["raw_response"] = exc.raw_response
            if getattr(exc, "metadata", None) is not None:
                record["generation_metadata"] = exc.metadata
            record["status"] = "error"
            record["error"] = f"{type(exc).__name__}: {exc}"

        return record
