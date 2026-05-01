"""Tiny LLM abstraction so the triager can run against Ollama or a deterministic mock."""

from __future__ import annotations

import json
import os
import re
from typing import Protocol

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential


class LLM(Protocol):
    """Anything that can take a prompt and return a string response."""

    name: str

    def complete(self, system: str, user: str) -> str:
        ...


class OllamaLLM:
    """Local Ollama backend."""

    def __init__(self, model: str, host: str | None = None, timeout: float = 120.0) -> None:
        self.model = model
        self.name = f"ollama:{model}"
        self.host = host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        self.timeout = timeout

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def complete(self, system: str, user: str) -> str:
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(
                f"{self.host}/api/generate",
                json={
                    "model": self.model,
                    "system": system,
                    "prompt": user,
                    "stream": False,
                    "format": "json",
                    "options": {"temperature": 0.0},
                },
            )
            resp.raise_for_status()
            return resp.json().get("response", "").strip()


class MockLLM:
    """Deterministic offline LLM used in tests and CI.

    Inspects the user prompt for keywords and produces a plausible classification.
    """

    name = "mock"

    def complete(self, system: str, user: str) -> str:  # noqa: ARG002
        text = user.lower()
        # Look at the first ISSUE block only (the one being classified).
        first = text.split("other open issues")[0]
        if "crash" in first or "error" in first or "exception" in first or "broken" in first:
            kind = "bug"
            priority = "high"
        elif "support" in first or "feature" in first or "would be nice" in first:
            kind = "feature"
            priority = "medium"
        elif "?" in first or "how do" in first or "documentation" in first:
            kind = "question"
            priority = "low"
        else:
            kind = "other"
            priority = "low"

        return json.dumps(
            {
                "kind": kind,
                "priority": priority,
                "duplicate_of": None,
                "rationale": f"keyword-based mock classification: {kind}",
            }
        )


_JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)


def parse_classification(response: str) -> dict:
    """Pull the JSON object out of an LLM response, with a safe fallback."""
    match = _JSON_BLOCK_RE.search(response)
    if not match:
        return {
            "kind": "other",
            "priority": "low",
            "duplicate_of": None,
            "rationale": "[parse-fallback] no JSON found",
        }
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return {
            "kind": "other",
            "priority": "low",
            "duplicate_of": None,
            "rationale": "[parse-fallback] invalid JSON",
        }
