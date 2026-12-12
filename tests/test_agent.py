import pytest

from app import agent
from app.rag import llm


def _router(action):
    def fake(system, user, schema):
        props = schema["properties"]
        if "action" in props:
            return {"action": action, "reason": "test"}
        if "question" in props:
            return {"question": "What do you want to know?"}
        raise AssertionError("search must not run for this route")

    return fake


def test_vague_question_gets_a_follow_up(monkeypatch):
    monkeypatch.setattr(llm, "chat_json", _router("clarify"))
    result = agent.run("tell me")
    assert result["action"] == "clarify"
    assert result["answer"] == "What do you want to know?"


def test_fields_without_a_document_falls_back_to_search(monkeypatch):
    monkeypatch.setattr(llm, "chat_json", _router("fields"))
    monkeypatch.setattr(agent.answer, "ask", lambda q, d=None: {"answer": "from search", "citations": []})
    assert agent.run("what fields were extracted?")["action"] == "search"


def test_unreadable_router_reply_falls_back_to_search(monkeypatch):
    def broken(*args):
        raise ValueError("cut off")

    monkeypatch.setattr(llm, "chat_json", broken)
    monkeypatch.setattr(agent.answer, "ask", lambda q, d=None: {"answer": "ok", "citations": []})
    assert agent.run("total?")["action"] == "search"


def test_search_route_returns_citations(monkeypatch):
    monkeypatch.setattr(llm, "chat_json", _router("search"))
    monkeypatch.setattr(
        agent.answer, "ask", lambda q, d=None: {"answer": "Rs. 21,240", "citations": [{"page": 1}]}
    )
    result = agent.run("total?", "doc")
    assert result["action"] == "search" and result["citations"] == [{"page": 1}]
