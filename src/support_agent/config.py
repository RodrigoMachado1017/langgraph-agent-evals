"""Runtime settings read from environment variables.

Nothing here is required: with no environment at all the agent runs with the
deterministic fake model and no tracing, which is what the tests and CI use.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

DEFAULT_MODEL = "meta-llama/llama-3.3-70b-instruct:free"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


@dataclass(frozen=True)
class Settings:
    llm_mode: str
    openrouter_api_key: str | None
    openrouter_model: str
    langfuse_public_key: str | None
    langfuse_secret_key: str | None

    @property
    def tracing_enabled(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)


def _clean(value: str | None) -> str | None:
    value = (value or "").strip()
    return value or None


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if env is None else env
    api_key = _clean(env.get("OPENROUTER_API_KEY"))
    mode = (_clean(env.get("LLM_MODE")) or ("openrouter" if api_key else "fake")).lower()
    if mode not in {"fake", "openrouter"}:
        raise ValueError(f"LLM_MODE must be 'fake' or 'openrouter', got {mode!r}")
    if mode == "openrouter" and not api_key:
        raise ValueError("LLM_MODE=openrouter needs OPENROUTER_API_KEY")
    return Settings(
        llm_mode=mode,
        openrouter_api_key=api_key,
        openrouter_model=_clean(env.get("OPENROUTER_MODEL")) or DEFAULT_MODEL,
        langfuse_public_key=_clean(env.get("LANGFUSE_PUBLIC_KEY")),
        langfuse_secret_key=_clean(env.get("LANGFUSE_SECRET_KEY")),
    )


def tracing_callbacks(settings: Settings) -> list[Any]:
    """Langfuse callback handler when both keys are set, otherwise nothing.

    The import is lazy so the package works without the optional `langfuse` extra.
    """
    if not settings.tracing_enabled:
        return []
    from langfuse.langchain import CallbackHandler

    return [CallbackHandler()]


def run_config(settings: Settings | None = None, **configurable: Any) -> dict[str, Any]:
    """Config dict for graph.invoke(): thread id plus tracing callbacks."""
    settings = settings or load_settings()
    config: dict[str, Any] = {"configurable": configurable}
    callbacks = tracing_callbacks(settings)
    if callbacks:
        config["callbacks"] = callbacks
    return config
