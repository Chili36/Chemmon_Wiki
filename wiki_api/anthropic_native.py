"""Native Anthropic SDK access for the selector and answerer.

Anthropic's OpenAI-compatible endpoint supports neither prompt caching nor enforced structured
output (it ignores response_format), so Anthropic models are called through the Messages API
instead. Other providers keep the OpenAI-compatible path in providers.py.
"""
from __future__ import annotations

import os
from typing import Any

import anthropic

SERVICE_KEY_ENV = "WIKI_ANTHROPIC_API_KEY"   # selector and answerer; optional
SHARED_KEY_ENV = "ANTHROPIC_API_KEY"         # content review, and the service when it has no key of its own

_clients: dict[str, anthropic.Anthropic] = {}


def _client(*key_envs: str) -> anthropic.Anthropic:
    """A client for the first of these variables that is set; one client per key."""
    api_key = next((os.environ[name] for name in key_envs if os.environ.get(name)), None)
    if not api_key:
        raise ValueError(f"{' or '.join(key_envs)} is not set (required for provider 'anthropic')")
    if api_key not in _clients:
        _clients[api_key] = anthropic.Anthropic(api_key=api_key)
    return _clients[api_key]


def native_client() -> anthropic.Anthropic:
    """The selector's and answerer's client: their own key if set, otherwise the shared one."""
    return _client(SERVICE_KEY_ENV, SHARED_KEY_ENV)


def review_client() -> anthropic.Anthropic:
    """The content review's client: always the shared key, so its spend stays off the service key."""
    return _client(SHARED_KEY_ENV)


def json_schema_format(schema: dict[str, Any]) -> dict[str, Any]:
    """output_config for an enforced JSON answer."""
    return {"format": {"type": "json_schema", "schema": schema}}


def response_text(message: Any) -> str:
    return "".join(block.text for block in message.content if getattr(block, "type", None) == "text")


def usage_dict(usage: Any, stop_reason: str | None) -> dict[str, int | str | None]:
    """Messages API usage in the shape the rest of the service records."""
    def count(name: str) -> int:
        return int(getattr(usage, name, 0) or 0) if usage is not None else 0
    tokens = {"input_tokens": count("input_tokens"), "output_tokens": count("output_tokens"),
              "cache_creation_input_tokens": count("cache_creation_input_tokens"),
              "cache_read_input_tokens": count("cache_read_input_tokens")}
    return {"stop_reason": stop_reason, **tokens, "total_tracked_tokens": sum(tokens.values())}
