import uuid

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from askdocs import storage
from askdocs.chunking import split_text
from askdocs.config import get_settings
from askdocs.embeddings import get_embedder
from askdocs.models import Chunk, Collection, Document, DocumentStatus
from askdocs.parsing import extract_text


async def ingest(document_id: uuid.UUID) -> None:
    """Parse → chunk → embed → store, moving the document through its statuses.

    Runs inside a Celery worker, so it owns a short-lived engine: each task run has
    its own event loop, and pooled asyncpg connections cannot cross loops.
    """
    settings = get_settings()
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    try:
        async with session_factory() as session:
            document = await session.get(Document, document_id)
            if document is None:
                return  # deleted while queued — nothing to do
            filename = document.filename
            collection = await session.get(Collection, document.collection_id)
            embedding_model = collection.embedding_model
            document.status = DocumentStatus.PROCESSING
            document.error = None
            await session.commit()

        try:
            text = extract_text(storage.document_path(document_id), filename)
            if not text.strip():
                # Deterministic failure (empty file, or scanned PDF with no text layer):
                # mark failed and return WITHOUT raising, so Celery does not retry.
                await _finish(
                    session_factory, document_id, DocumentStatus.FAILED, "no extractable text"
                )
                return
            chunks = split_text(text, settings.chunk_size, settings.chunk_overlap)
            embedder = get_embedder(embedding_model)

            async with session_factory() as session:
                for start in range(0, len(chunks), settings.embedding_batch_size):
                    batch = chunks[start : start + settings.embedding_batch_size]
                    vectors = await embedder.embed(batch)
                    await session.execute(
                        insert(Chunk)
                        .values(
                            [
                                {
                                    "id": uuid.uuid4(),
                                    "document_id": document_id,
                                    "ordinal": start + offset,
                                    "text": chunk_text,
                                    "embedding": vector,
                                }
                                for offset, (chunk_text, vector) in enumerate(
                                    zip(batch, vectors, strict=True)
                                )
                            ]
                        )
                        .on_conflict_do_nothing(index_elements=["document_id", "ordinal"])
                    )
                    await session.commit()  # each batch is durable: a retry resumes, not restarts

            await _finish(session_factory, document_id, DocumentStatus.READY, None)
        except Exception as exc:
            await _finish(session_factory, document_id, DocumentStatus.FAILED, str(exc)[:500])
            raise
    finally:
        await engine.dispose()


async def _finish(
    session_factory: async_sessionmaker,
    document_id: uuid.UUID,
    status: DocumentStatus,
    error: str | None,
) -> None:
    async with session_factory() as session:
        document = await session.get(Document, document_id)
        if document is None:
            return
        document.status = status
        document.error = error
        await session.commit()
