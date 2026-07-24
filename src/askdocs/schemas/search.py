import uuid

from pydantic import BaseModel, Field


class SearchIn(BaseModel):
    query: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=20)


class SearchHit(BaseModel):
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    filename: str
    ordinal: int
    text: str
    score: float


class SearchOut(BaseModel):
    results: list[SearchHit]
