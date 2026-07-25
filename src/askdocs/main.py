from importlib.metadata import version

from fastapi import FastAPI

from askdocs.routers import auth, chat, collections, documents, health, search

app = FastAPI(title="askdocs", version=version("askdocs"))
app.include_router(health.router)
app.include_router(auth.router, prefix="/v1")
app.include_router(collections.router, prefix="/v1")
app.include_router(documents.router, prefix="/v1")
app.include_router(search.router, prefix="/v1")
app.include_router(chat.router, prefix="/v1")
