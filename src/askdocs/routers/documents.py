import uuid

from fastapi import APIRouter, HTTPException, UploadFile, status
from sqlalchemy import select

from askdocs import storage
from askdocs.config import get_settings
from askdocs.deps import CurrentUser, SessionDep, owned_collection, owned_document
from askdocs.models import Document
from askdocs.schemas.collections import DocumentOut
from askdocs.tasks import ingest_document

router = APIRouter(tags=["documents"])


@router.post("/collections/{collection_id}/documents", status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    collection_id: uuid.UUID, file: UploadFile, user: CurrentUser, session: SessionDep
) -> DocumentOut:
    await owned_collection(collection_id, user.id, session)

    if file.size is not None and file.size > get_settings().max_upload_bytes:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File too large")

    data = await file.read()
    document = Document(collection_id=collection_id, filename=file.filename or "unnamed")
    session.add(document)
    await session.flush()  # assign document.id before we name the file with it
    storage.save_document(document.id, data)
    await session.commit()

    ingest_document.delay(str(document.id))  # enqueue AFTER commit: row must be visible first
    return DocumentOut.model_validate(document)


@router.get("/collections/{collection_id}/documents")
async def list_documents(
    collection_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> list[DocumentOut]:
    await owned_collection(collection_id, user.id, session)
    result = await session.scalars(
        select(Document)
        .where(Document.collection_id == collection_id)
        .order_by(Document.created_at)
    )
    return [DocumentOut.model_validate(d) for d in result]


@router.get("/documents/{document_id}")
async def get_document(
    document_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> DocumentOut:
    document = await owned_document(document_id, user.id, session)
    return DocumentOut.model_validate(document)


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(document_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> None:
    document = await owned_document(document_id, user.id, session)
    await session.delete(document)
    await session.commit()
    storage.delete_document(document_id)
