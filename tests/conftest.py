"""Shared fixtures. Every test runs offline: env keys are cleared and sockets are blocked."""

from __future__ import annotations

import socket

import pytest

_ENV_KEYS = (
    "LLM_MODE",
    "OPENROUTER_API_KEY",
    "OPENROUTER_MODEL",
    "LANGFUSE_PUBLIC_KEY",
    "LANGFUSE_SECRET_KEY",
)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    for key in _ENV_KEYS:
        monkeypatch.delenv(key, raising=False)

    def _blocked(*args, **kwargs):
        raise RuntimeError("network access is not allowed in tests")

    monkeypatch.setattr(socket, "create_connection", _blocked)
    monkeypatch.setattr(socket.socket, "connect", _blocked)
