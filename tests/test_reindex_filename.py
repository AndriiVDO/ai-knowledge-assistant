
from uuid import uuid4

from fastapi.testclient import TestClient

from backend import documents
from backend.main import app


client = TestClient(app)


def test_reindex_preserves_original_filename(monkeypatch, tmp_path):
    """Re-indexing must preserve the original uploaded filename."""

    document_id = str(uuid4())
    original_filename = "Statistics_Lecture.pdf"

    # Create a temporary PDF placeholder.
    pdf_path = tmp_path / f"{document_id}.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n")

    monkeypatch.setattr(documents, "UPLOAD_DIR", tmp_path)

    monkeypatch.setattr(
        documents,
        "get_document_filename",
        lambda doc_id: original_filename,
    )

    captured = {}

    def fake_index_document(document_id, filename, file_path):
        captured["document_id"] = document_id
        captured["filename"] = filename
        captured["file_path"] = file_path

        return {
            "document_id": document_id,
            "saved_chunks": 5,
            "status": "indexed",
        }

    monkeypatch.setattr(
        documents,
        "index_document",
        fake_index_document,
    )

    response = client.post(f"/documents/{document_id}/index")

    assert response.status_code == 200
    assert response.json()["status"] == "indexed"

    assert captured["document_id"] == document_id
    assert captured["filename"] == original_filename
    assert captured["file_path"] == pdf_path


def test_reindex_missing_metadata(monkeypatch, tmp_path):
    """Return 404 if document metadata does not exist."""

    document_id = str(uuid4())

    pdf_path = tmp_path / f"{document_id}.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n")

    monkeypatch.setattr(documents, "UPLOAD_DIR", tmp_path)

    monkeypatch.setattr(
        documents,
        "get_document_filename",
        lambda doc_id: None,
    )

    response = client.post(f"/documents/{document_id}/index")

    assert response.status_code == 404
    assert response.json()["detail"] == "Document metadata not found"
