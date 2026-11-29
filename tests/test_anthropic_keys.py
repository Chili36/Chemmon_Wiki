"""Which Anthropic key each caller uses: the service has its own, the content review keeps the shared one."""
from __future__ import annotations

import pytest

import wiki_api.anthropic_native as N


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(N, "_clients", {})
    monkeypatch.delenv(N.SERVICE_KEY_ENV, raising=False)
    monkeypatch.delenv(N.SHARED_KEY_ENV, raising=False)


def test_service_uses_its_own_key_when_set(monkeypatch):
    monkeypatch.setenv("WIKI_ANTHROPIC_API_KEY", "service-key")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "shared-key")
    assert N.native_client().api_key == "service-key"


def test_service_falls_back_to_the_shared_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "shared-key")
    assert N.native_client().api_key == "shared-key"


def test_an_empty_service_key_counts_as_unset(monkeypatch):
    monkeypatch.setenv("WIKI_ANTHROPIC_API_KEY", "")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "shared-key")
    assert N.native_client().api_key == "shared-key"


def test_review_ignores_the_service_key(monkeypatch):
    monkeypatch.setenv("WIKI_ANTHROPIC_API_KEY", "service-key")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "shared-key")
    assert N.review_client().api_key == "shared-key"
    assert N.native_client().api_key == "service-key"


def test_review_needs_the_shared_key(monkeypatch):
    monkeypatch.setenv("WIKI_ANTHROPIC_API_KEY", "service-key")
    with pytest.raises(ValueError, match="ANTHROPIC_API_KEY is not set"):
        N.review_client()


def test_service_error_names_both_keys():
    with pytest.raises(ValueError, match="WIKI_ANTHROPIC_API_KEY or ANTHROPIC_API_KEY"):
        N.native_client()


def test_a_client_is_reused_per_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "shared-key")
    assert N.native_client() is N.review_client()
