import asyncio
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from askdocs.config import get_settings
from askdocs.services import ingestion


def _set_document_status(document_id: str, status: str) -> None:
    async def run() -> None:
        engine = create_async_engine(get_settings().database_url, poolclass=NullPool)
        async with engine.begin() as conn:
            await conn.execute(
                text("UPDATE documents SET status = :s WHERE id = :id"),
                {"s": status, "id": document_id},
            )
        await engine.dispose()

    asyncio.run(run())


@pytest.fixture
def no_enqueue(monkeypatch):
    """Stop the upload endpoint from pushing to Celery; we drive ingestion by hand."""
    monkeypatch.setattr("askdocs.routers.documents.ingest_document.delay", lambda *a, **k: None)


def _upload(client, headers, collection_id, name, body: bytes) -> str:
    r = client.post(
        f"/v1/collections/{collection_id}/documents",
        headers=headers,
        files={"file": (name, body, "text/plain")},
    )
    assert r.status_code == 202
    assert r.json()["status"] == "pending"
    return r.json()["id"]


def test_upload_ingest_search_and_chat(client, auth_headers, no_enqueue) -> None:
    cid = client.post("/v1/collections", json={"name": "kb"}, headers=auth_headers).json()["id"]
    text = b"Refunds cannot be reversed once processed. Evidence must be submitted for disputes."
    did = _upload(client, auth_headers, cid, "kb.txt", text)

    asyncio.run(ingestion.ingest(uuid.UUID(did)))  # run the worker's job synchronously

    doc = client.get(f"/v1/documents/{did}", headers=auth_headers).json()
    assert doc["status"] == "ready"

    hits = client.post(
        f"/v1/collections/{cid}/search",
        json={"query": "can a refund be reversed", "limit": 3},
        headers=auth_headers,
    ).json()["results"]
    assert len(hits) >= 1
    assert all(0.0 <= hit["score"] <= 1.0 for hit in hits)

    chat = client.post(
        f"/v1/collections/{cid}/chat",
        json={"message": "can a refund be reversed?"},
        headers=auth_headers,
    )
    assert chat.status_code == 200
    assert chat.headers["content-type"].startswith("text/event-stream")
    assert "data:" in chat.text
    assert "citations" in chat.text


def test_empty_document_is_marked_failed(client, auth_headers, no_enqueue) -> None:
    cid = client.post("/v1/collections", json={"name": "kb"}, headers=auth_headers).json()["id"]
    did = _upload(client, auth_headers, cid, "empty.txt", b"   \n  \n")

    asyncio.run(ingestion.ingest(uuid.UUID(did)))

    doc = client.get(f"/v1/documents/{did}", headers=auth_headers).json()
    assert doc["status"] == "failed"
    assert doc["error"] == "no extractable text"


def test_search_ignores_non_ready_documents(client, auth_headers, no_enqueue) -> None:
    cid = client.post("/v1/collections", json={"name": "kb"}, headers=auth_headers).json()["id"]
    did = _upload(client, auth_headers, cid, "kb.txt", b"refund policy for reversed payments")
    asyncio.run(ingestion.ingest(uuid.UUID(did)))

    def search() -> list:
        return client.post(
            f"/v1/collections/{cid}/search",
            json={"query": "refund", "limit": 5},
            headers=auth_headers,
        ).json()["results"]

    assert len(search()) >= 1  # ready → searchable
    _set_document_status(did, "processing")
    assert search() == []  # not ready → its chunks must not leak into results


def test_ingestion_is_idempotent(client, auth_headers, no_enqueue) -> None:
    cid = client.post("/v1/collections", json={"name": "kb"}, headers=auth_headers).json()["id"]
    did = _upload(client, auth_headers, cid, "kb.txt", b"one two three four five six seven eight")

    asyncio.run(ingestion.ingest(uuid.UUID(did)))
    first = client.post(
        f"/v1/collections/{cid}/search", json={"query": "two", "limit": 20}, headers=auth_headers
    ).json()["results"]

    asyncio.run(ingestion.ingest(uuid.UUID(did)))  # a retry must not duplicate chunks
    second = client.post(
        f"/v1/collections/{cid}/search", json={"query": "two", "limit": 20}, headers=auth_headers
    ).json()["results"]

    assert len(first) == len(second)
