from __future__ import annotations

import sys
import types

import pytest

from support_agent.config import load_settings, run_config, tracing_callbacks


def test_default_mode_is_fake_without_keys():
    """@spec:AC-011 sem chave de API o agente usa o modelo falso"""
    settings = load_settings({})
    assert settings.llm_mode == "fake"
    assert settings.openrouter_api_key is None


def test_openrouter_mode_requires_key():
    """@spec:AC-011 modo real sem chave falha cedo, com mensagem clara"""
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        load_settings({"LLM_MODE": "openrouter"})


def test_tracing_off_without_langfuse_keys():
    """@spec:AC-013 sem as chaves do Langfuse não há callback e nada quebra"""
    settings = load_settings({})
    assert tracing_callbacks(settings) == []
    assert "callbacks" not in run_config(settings, thread_id="t1")


def test_tracing_on_with_langfuse_keys(monkeypatch):
    """@spec:AC-013 com as chaves do Langfuse a execução recebe o callback de rastreamento"""

    class FakeHandler:
        pass

    fake_module = types.ModuleType("langfuse.langchain")
    fake_module.CallbackHandler = FakeHandler
    monkeypatch.setitem(sys.modules, "langfuse", types.ModuleType("langfuse"))
    monkeypatch.setitem(sys.modules, "langfuse.langchain", fake_module)

    settings = load_settings({"LANGFUSE_PUBLIC_KEY": "pk", "LANGFUSE_SECRET_KEY": "sk"})
    config = run_config(settings, thread_id="t1")
    assert config["configurable"] == {"thread_id": "t1"}
    assert len(config["callbacks"]) == 1
    assert isinstance(config["callbacks"][0], FakeHandler)
