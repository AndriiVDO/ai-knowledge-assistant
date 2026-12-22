"""Tests for answer handling without a real language model."""

from types import SimpleNamespace

import pytest

from backend import llm


def use_fake_ollama(monkeypatch, answer):
    captured = {}

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def chat(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(message=SimpleNamespace(content=answer))

    monkeypatch.setattr(llm, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(llm, "Client", FakeClient)
    return captured


@pytest.mark.parametrize(
    "answer", ["[Page 1]", " [Page 1], [Page 4].\n", "", None]
)
def test_answer_without_text_becomes_no_answer_message(monkeypatch, answer):
    use_fake_ollama(monkeypatch, answer)

    result = llm.generate_answer("Frage?", "[Page 1]\nText")

    assert result == llm.NO_ANSWER_MESSAGE


def test_normal_answer_is_kept(monkeypatch):
    captured = use_fake_ollama(monkeypatch, "Var(X) = 1.111 [Page 1]")

    result = llm.generate_answer("Frage?", "[Page 1]\nText")

    assert result == "Var(X) = 1.111 [Page 1]"
    assert "[Page 1]\nText" in captured["messages"][1]["content"]
