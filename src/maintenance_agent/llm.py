"""One small interface to the LLM, so the provider can be swapped in a single place."""

import json
import os
from dataclasses import dataclass
from typing import Protocol

import httpx


@dataclass
class Reply:
    data: dict
    input_tokens: int = 0
    output_tokens: int = 0


class LLMError(Exception):
    """The model was unreachable, too slow, or did not return valid JSON."""


class LLM(Protocol):
    def ask(self, system: str, user: str, schema: dict) -> Reply: ...


class OllamaLLM:
    """A local model. `format` makes Ollama return JSON that follows the schema."""

    def __init__(self, model: str | None = None, timeout: float = 120, retries: int = 1):
        self.model = model or os.environ.get("LLM_MODEL", "llama3.2:3b")
        self.url = os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/api/chat"
        self.timeout, self.retries = timeout, retries

    def ask(self, system: str, user: str, schema: dict) -> Reply:
        body = {
            "model": self.model,
            "stream": False,
            "format": schema,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "options": {"temperature": 0, "num_predict": 300, "num_ctx": 4096},
        }
        error: Exception | None = None
        for _ in range(self.retries + 1):
            try:
                response = httpx.post(self.url, json=body, timeout=self.timeout)
                response.raise_for_status()
                result = response.json()
                return Reply(
                    json.loads(result["message"]["content"]),
                    result.get("prompt_eval_count", 0),
                    result.get("eval_count", 0),
                )
            except (httpx.HTTPError, json.JSONDecodeError, KeyError) as exc:
                error = exc
        raise LLMError(f"{type(error).__name__}: {error}")
