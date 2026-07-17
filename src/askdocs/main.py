from importlib.metadata import version
from typing import Annotated

from fastapi import Depends, FastAPI
from pydantic import BaseModel

from askdocs.config import Settings, get_settings
from askdocs.routers import auth, collections

VERSION = version("askdocs")

app = FastAPI(title="askdocs", version=VERSION)
app.include_router(auth.router, prefix="/v1")
app.include_router(collections.router, prefix="/v1")


class HealthResponse(BaseModel):
    status: str
    version: str
    env: str


@app.get("/health")
def health(settings: Annotated[Settings, Depends(get_settings)]) -> HealthResponse:
    return HealthResponse(status="ok", version=VERSION, env=settings.env)
