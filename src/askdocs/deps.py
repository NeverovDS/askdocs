import uuid
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from askdocs import security
from askdocs.db import get_session
from askdocs.models import Collection, Document, User

SessionDep = Annotated[AsyncSession, Depends(get_session)]

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    session: SessionDep,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if creds is None:
        raise unauthorized
    user_id = security.decode_access_token(creds.credentials)
    if user_id is None:
        raise unauthorized
    user = await session.get(User, user_id)
    if user is None:
        raise unauthorized
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def owned_collection(
    collection_id: uuid.UUID, user_id: uuid.UUID, session: AsyncSession
) -> Collection:
    """Load a collection only if it belongs to the user; a foreign one is a 404, not 403."""
    collection = await session.scalar(
        select(Collection).where(Collection.id == collection_id, Collection.owner_id == user_id)
    )
    if collection is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Collection not found")
    return collection


async def owned_document(
    document_id: uuid.UUID, user_id: uuid.UUID, session: AsyncSession
) -> Document:
    document = await session.scalar(
        select(Document)
        .join(Collection)
        .where(Document.id == document_id, Collection.owner_id == user_id)
    )
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    return document
