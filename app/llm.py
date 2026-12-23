"""LLM provider abstraction.

Works in three modes, picked from environment variables:
  GEMINI_API_KEY  -> Google Gemini (free tier friendly)
  OPENAI_API_KEY  -> OpenAI
  neither         -> deterministic mock, so the demo and tests run offline

The rest of the app only calls `complete(prompt)` and never cares which
provider answered. That is the point: swapping models is a config change,
not a rewrite.
"""
from __future__ import annotations

import json
import os
import urllib.request


def provider_name() -> str:
    if os.getenv("GEMINI_API_KEY"):
        return "gemini"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    return "mock"


def complete(prompt: str, system: str = "You are a helpful AI assistant.") -> str:
    provider = provider_name()
    if provider == "gemini":
        return _gemini(prompt, system)
    if provider == "openai":
        return _openai(prompt, system)
    return _mock(prompt)


def _post(url: str, payload: dict, headers: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def _gemini(prompt: str, system: str) -> str:
    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}"
        f":generateContent?key={os.environ['GEMINI_API_KEY']}"
    )
    data = _post(url, {"contents": [{"parts": [{"text": f"{system}\n\n{prompt}"}]}]}, {})
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _openai(prompt: str, system: str) -> str:
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    data = _post(
        "https://api.openai.com/v1/chat/completions",
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        },
        {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
    )
    return data["choices"][0]["message"]["content"]


def _mock(prompt: str) -> str:
    """Offline stand-in: returns structured, template-based text.

    It exists so anyone can clone the repo and run the full demo without
    an API key. Real keys switch the same code paths to a live model.
    """
    return (
        "[mock-llm] Generated from prompt: "
        + prompt.strip().splitlines()[0][:120]
    )
