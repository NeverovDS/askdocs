import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from askdocs.embeddings import get_embedder
from askdocs.models import Chunk, Document, DocumentStatus


@dataclass
class Retrieved:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    filename: str
    ordinal: int
    text: str
    score: float


async def retrieve(
    session: AsyncSession,
    collection_id: uuid.UUID,
    query: str,
    limit: int,
    embedding_model: str,
) -> list[Retrieved]:
    """Embed the query and return the closest chunks in the collection, by cosine similarity.

    `embedding_model` is the collection's own model, so the query is embedded with the same
    model as its chunks — vectors from different models are not comparable.
    Shared by /search (returns them) and /chat (feeds them to the LLM).
    """
    [query_vector] = await get_embedder(embedding_model).embed([query])
    # cosine_distance is the <=> operator; ORDER BY on it uses the HNSW index
    distance = Chunk.embedding.cosine_distance(query_vector)

    rows = await session.execute(
        select(
            Chunk.id,
            Chunk.document_id,
            Document.filename,
            Chunk.ordinal,
            Chunk.text,
            (1 - distance).label("score"),  # cosine similarity: higher = closer
        )
        .join(Document, Document.id == Chunk.document_id)
        # only fully-ingested documents: a processing/failed doc must not leak partial chunks
        .where(
            Document.collection_id == collection_id,
            Document.status == DocumentStatus.READY,
        )
        .order_by(distance)
        .limit(limit)
    )
    return [Retrieved(*row) for row in rows]
