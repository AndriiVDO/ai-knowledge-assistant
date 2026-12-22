
from unittest.mock import MagicMock
from uuid import uuid4

import numpy as np
import pytest

from backend import repository


DOCUMENT_ID = str(uuid4())
QUERY_VECTOR = np.ones(384, dtype=np.float32)



def make_mock_connection(monkeypatch, rows):
    """Mock PostgreSQL without connecting to a real database."""
    connection = MagicMock()

    # Return the same connection inside the 'with' block.
    connection.__enter__.return_value = connection

    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchall.return_value = rows

    monkeypatch.setattr(
        repository,
        "get_connection",
        lambda: connection,
    )
    monkeypatch.setattr(
        repository,
        "register_vector",
        lambda conn: None,
    )

    return cursor



def test_search_without_min_score(monkeypatch):
    cursor = make_mock_connection(
        monkeypatch,
        [
            (1, 2, "Relevant content", 0.88),
            (2, 3, "Less relevant content", 0.42),
        ],
    )

    results = repository.search_similar_chunks(
        document_id=DOCUMENT_ID,
        query_embedding=QUERY_VECTOR,
        top_k=3,
    )

    assert len(results) == 2
    assert results[0]["score"] == 0.88
    assert results[1]["score"] == 0.42

    params = cursor.execute.call_args.args[1]
    assert params[2] is None
    assert params[4] is None


def test_search_with_min_score(monkeypatch):
    cursor = make_mock_connection(
        monkeypatch,
        [(1, 2, "Relevant content", 0.88)],
    )

    results = repository.search_similar_chunks(
        document_id=DOCUMENT_ID,
        query_embedding=QUERY_VECTOR,
        top_k=3,
        min_score=0.65,
    )

    assert len(results) == 1
    assert results[0]["score"] == 0.88

    params = cursor.execute.call_args.args[1]
    assert params[2] == 0.65
    assert params[4] == 0.65


@pytest.mark.parametrize("min_score", [-1.1, 1.1])
def test_invalid_min_score(min_score):
    with pytest.raises(ValueError, match="min_score"):
        repository.search_similar_chunks(
            document_id=DOCUMENT_ID,
            query_embedding=QUERY_VECTOR,
            min_score=min_score,
        )
