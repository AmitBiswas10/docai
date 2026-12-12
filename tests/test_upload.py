import os
import tempfile

tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{tmp}/uploads"

import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient

from app.config import settings
from app.main import app
from app.rag import chunk, embed, llm, store
from app.worker import celery_app
from samples.make_samples import INVOICE, make_pdf

celery_app.conf.task_always_eager = True  # run jobs inline, no Redis needed


def fake_llm(system, user, schema):
    props = schema["properties"]
    if "action" in props:
        return {"action": "fields" if "fields" in user.lower() else "search", "reason": "test"}
    if "doc_type" in props:
        return {"doc_type": "invoice"}
    if "answer" in props:
        return {"answer": "Rs. 21,240", "used_sources": [1, 99]}
    return {"invoice_number": "INV-2041"}


@pytest.fixture
def client(monkeypatch):
    # Models are faked: these tests check the plumbing, not answer quality.
    memory = QdrantClient(":memory:")
    monkeypatch.setattr(store, "client", lambda: memory)
    monkeypatch.setattr(embed, "embed_texts", lambda texts: [[1.0, 0.0]] * len(texts))
    monkeypatch.setattr(embed, "embed_query", lambda text: [1.0, 0.0])
    monkeypatch.setattr(llm, "chat_json", fake_llm)
    with TestClient(app) as c:
        yield c


def _upload(client, data):
    res = client.post("/documents", files={"file": ("a.pdf", data, "application/pdf")})
    assert res.status_code == 202
    return client.get(f"/documents/{res.json()['id']}").json()


def test_upload_extract_and_ask(client):
    doc = _upload(client, make_pdf(INVOICE))
    assert doc["status"] == "done", doc["error"]
    assert doc["doc_type"] == "invoice"
    assert doc["fields"] == {"invoice_number": "INV-2041"}

    res = client.post("/ask", json={"question": "What is the total?", "document_id": doc["id"]})
    citations = res.json()["citations"]
    assert [c["source"] for c in citations] == [1]  # the invented source 99 is dropped
    assert "INV-2041" in citations[0]["snippet"]


def test_unknown_document_filter_finds_nothing(client):
    _upload(client, make_pdf(INVOICE))
    res = client.post("/ask", json={"question": "What is the total?", "document_id": "nope"})
    assert res.json()["citations"] == []


def test_damaged_pdf_fails_with_reason(client):
    doc = _upload(client, b"%PDF-1.4 broken")
    assert doc["status"] == "failed"
    assert doc["error"]


def test_long_page_is_split_with_overlap():
    text = " ".join(f"word{i}" for i in range(600))
    parts = chunk.chunk_pages([text])
    assert len(parts) > 1
    assert all(len(p["text"]) <= settings.chunk_size for p in parts)
    assert "word599" in parts[-1]["text"]


def test_non_pdf_is_rejected(client):
    res = client.post("/documents", files={"file": ("a.pdf", b"hello", "application/pdf")})
    assert res.status_code == 415


def test_unknown_document(client):
    assert client.get("/documents/nope").status_code == 404


def test_agent_returns_saved_fields(client):
    doc = _upload(client, make_pdf(INVOICE))
    res = client.post("/agent", json={"question": "Show the extracted fields", "document_id": doc["id"]})
    body = res.json()
    assert body["action"] == "fields"
    assert "INV-2041" in body["answer"]
