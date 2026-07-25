import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from askdocs import storage
from askdocs.config import get_settings
from askdocs.deps import CurrentUser, SessionDep
from askdocs.models import Collection
from askdocs.schemas.collections import CollectionCreate, CollectionDetailOut, CollectionOut

router = APIRouter(prefix="/collections", tags=["collections"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_collection(
    data: CollectionCreate, user: CurrentUser, session: SessionDep
) -> CollectionOut:
    collection = Collection(
        owner_id=user.id,
        name=data.name,
        embedding_model=get_settings().embedding_model,
    )
    session.add(collection)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Collection already exists") from None
    return CollectionOut.model_validate(collection)


@router.get("")
async def list_collections(user: CurrentUser, session: SessionDep) -> list[CollectionOut]:
    result = await session.scalars(
        select(Collection).where(Collection.owner_id == user.id).order_by(Collection.created_at)
    )
    return [CollectionOut.model_validate(c) for c in result]


@router.get("/{collection_id}")
async def get_collection(
    collection_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> CollectionDetailOut:
    collection = await session.scalar(
        select(Collection)
        .options(selectinload(Collection.documents))
        .where(Collection.id == collection_id, Collection.owner_id == user.id)
    )
    if collection is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Collection not found")
    return CollectionDetailOut.model_validate(collection)


@router.delete("/{collection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_collection(
    collection_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> None:
    collection = await session.scalar(
        select(Collection)
        .options(selectinload(Collection.documents))
        .where(Collection.id == collection_id, Collection.owner_id == user.id)
    )
    if collection is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Collection not found")
    document_ids = [document.id for document in collection.documents]
    await session.delete(collection)  # cascades to documents and chunks in the DB
    await session.commit()
    for document_id in document_ids:  # DB cascade cannot touch disk — clean up files too
        storage.delete_document(document_id)
