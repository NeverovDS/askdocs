from importlib.metadata import version
from typing import Annotated

from fastapi import Depends, FastAPI
from pydantic import BaseModel

from askdocs.config import Settings, get_settings

VERSION = version("askdocs")

app = FastAPI(title="askdocs", version=VERSION)


class HealthResponse(BaseModel):
    status: str
    version: str
    env: str


@app.get("/health")
def health(settings: Annotated[Settings, Depends(get_settings)]) -> HealthResponse:
    return HealthResponse(status="ok", version=VERSION, env=settings.env)
