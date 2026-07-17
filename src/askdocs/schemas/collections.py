import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from askdocs.models import DocumentStatus


class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class CollectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    embedding_model: str
    created_at: datetime


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    status: DocumentStatus
    error: str | None
    created_at: datetime


class CollectionDetailOut(CollectionOut):
    documents: list[DocumentOut]
