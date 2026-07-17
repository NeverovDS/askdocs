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


@router.get("/health")
def health(settings: Annotated[Settings, Depends(get_settings)]) -> HealthResponse:
    return HealthResponse(status="ok", version=VERSION, env=settings.env)
