from importlib.metadata import version
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from askdocs.config import Settings, get_settings

router = APIRouter(tags=["health"])

VERSION = version("askdocs")


class HealthResponse(BaseModel):
    status: str
    version: str
    env: str
    embedding_provider: str
    chat_provider: str


@router.get("/health")
def health(settings: Annotated[Settings, Depends(get_settings)]) -> HealthResponse:
    # Providers are reported (not secret) so a client can tell whether real models are wired in.
    return HealthResponse(
        status="ok",
        version=VERSION,
        env=settings.env,
        embedding_provider=settings.embedding_provider,
        chat_provider=settings.chat_provider,
    )
