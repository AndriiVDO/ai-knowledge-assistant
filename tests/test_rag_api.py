
from fastapi.testclient import TestClient
import httpx
from backend.main import app
from backend import documents


client = TestClient(app)

DOCUMENT_ID = "5756cef4-461f-4b00-81e4-68ccdc1c86d3"


def test_ask_document_success(monkeypatch):
    """Test RAG API without running real AI models."""

    def fake_retrieve_context(
        document_id, question, top_k, min_score=None, search_mode="semantic"
    ):
        return {
            "question": question,
            "context": "[Source: page 1, chunk 2]\nVar(X) = E(X²) - µ²",
            "sources": [
                {
                    "page": 1,
                    "chunk_id": 2,
                    "score": 0.7858,
                }
            ],
        }

    def fake_generate_answer(question, context):
        return "Дисперсія обчислюється за формулою Var(X) = E(X²) - µ²."

    monkeypatch.setattr(
        documents,
        "retrieve_context",
        fake_retrieve_context,
    )

    monkeypatch.setattr(
        documents,
        "generate_answer",
        fake_generate_answer,
    )

    response = client.post(
        f"/documents/{DOCUMENT_ID}/ask",
        json={
            "question": "Як розрахувати дисперсію?",
            "top_k": 2,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["document_id"] == DOCUMENT_ID
    assert "Дисперсія" in data["answer"]
    assert len(data["sources"]) == 1
    assert data["sources"][0]["page"] == 1
    assert data["model"] == "local-llm"


def test_ask_document_invalid_id():
    response = client.post(
        "/documents/invalid-id/ask",
        json={"question": "What is variance?"},
    )

    assert response.status_code == 400


def test_ask_document_empty_question():
    response = client.post(
        f"/documents/{DOCUMENT_ID}/ask",
        json={"question": ""},
    )

    assert response.status_code == 422


def test_ask_document_invalid_top_k():
    response = client.post(
        f"/documents/{DOCUMENT_ID}/ask",
        json={
            "question": "What is variance?",
            "top_k": 0,
        },
    )

    assert response.status_code == 422


def test_ask_document_no_indexed_content(monkeypatch):
    monkeypatch.setattr(
        documents,
        "retrieve_context",
        lambda document_id, question, top_k, min_score=None, search_mode="semantic": {
            "question": question,
            "context": "",
            "sources": [],
        },
    )

    response = client.post(
        f"/documents/{DOCUMENT_ID}/ask",
        json={"question": "What is variance?"},
    )

    assert response.status_code == 404


def test_ask_document_ollama_timeout(monkeypatch):
    """Return HTTP 504 when the AI model times out."""

    monkeypatch.setattr(
        documents,
        "retrieve_context",
        lambda document_id, question, top_k, min_score=None, search_mode="semantic": {
            "question": question,
            "context": "[Source: page 1, chunk 1]\nTest content",
            "sources": [
                {"page": 1, "chunk_id": 1, "score": 0.9}
            ],
        },
    )

    def fake_generate_answer(question, context):
        raise httpx.ReadTimeout("Model timed out")

    monkeypatch.setattr(
        documents,
        "generate_answer",
        fake_generate_answer,
    )

    response = client.post(
        f"/documents/{DOCUMENT_ID}/ask",
        json={"question": "What is variance?"},
    )

    assert response.status_code == 504
    assert response.json()["detail"] == "AI model response timed out"


def test_ask_document_ollama_unavailable(monkeypatch):
    """Return HTTP 503 when Ollama is unavailable."""

    monkeypatch.setattr(
        documents,
        "retrieve_context",
        lambda document_id, question, top_k, min_score=None, search_mode="semantic": {
            "question": question,
            "context": "[Source: page 1, chunk 1]\nTest content",
            "sources": [
                {"page": 1, "chunk_id": 1, "score": 0.9}
            ],
        },
    )

    def fake_generate_answer(question, context):
        raise httpx.ConnectError("Connection refused")

    monkeypatch.setattr(
        documents,
        "generate_answer",
        fake_generate_answer,
    )

    response = client.post(
        f"/documents/{DOCUMENT_ID}/ask",
        json={"question": "What is variance?"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "AI model service is unavailable"


def test_ask_document_passes_min_score(monkeypatch):
    """Verify that the API forwards retrieval parameters."""

    captured = {}

    def fake_retrieve_context(
        document_id,
        question,
        top_k,
        min_score=None,
        search_mode="semantic",
    ):
        captured["document_id"] = document_id
        captured["question"] = question
        captured["top_k"] = top_k
        captured["min_score"] = min_score
        captured["search_mode"] = search_mode

        return {
            "question": question,
            "context": "[Source: page 1, chunk 1]\nTest content",
            "sources": [
                {"page": 1, "chunk_id": 1, "score": 0.85}
            ],
        }

    monkeypatch.setattr(
        documents,
        "retrieve_context",
        fake_retrieve_context,
    )

    monkeypatch.setattr(
        documents,
        "generate_answer",
        lambda question, context: "Test answer",
    )

    response = client.post(
        f"/documents/{DOCUMENT_ID}/ask",
        json={
            "question": "What is variance?",
            "top_k": 5,
            "min_score": 0.65,
            "search_mode": "hybrid",
        },
    )

    assert response.status_code == 200
    assert captured["document_id"] == DOCUMENT_ID
    assert captured["question"] == "What is variance?"
    assert captured["top_k"] == 5
    assert captured["min_score"] == 0.65
    assert captured["search_mode"] == "hybrid"


def test_ask_document_rejects_unknown_search_mode():
    response = client.post(
        f"/documents/{DOCUMENT_ID}/ask",
        json={"question": "What is variance?", "search_mode": "magic"},
    )

    assert response.status_code == 422
