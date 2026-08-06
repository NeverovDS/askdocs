from importlib.metadata import version

from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from askdocs.ratelimit import limiter
from askdocs.routers import auth, chat, collections, documents, health, search, ui

app = FastAPI(title="askdocs", version=version("askdocs"))
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)  # applies the default per-IP limit to every route
app.include_router(health.router)
app.include_router(ui.router)  # GET /ui — browser demo page (not part of the API surface)
app.include_router(auth.router, prefix="/v1")
app.include_router(collections.router, prefix="/v1")
app.include_router(documents.router, prefix="/v1")
app.include_router(search.router, prefix="/v1")
app.include_router(chat.router, prefix="/v1")
