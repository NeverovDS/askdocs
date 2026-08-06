from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter(tags=["ui"])

# A single self-contained page (auth → upload → ask) for trying the API from a browser.
# It is a demo convenience only; the API itself stays headless and fully usable without it.
_INDEX = Path(__file__).resolve().parent.parent / "static" / "index.html"


@router.get("/ui", include_in_schema=False)
async def demo_ui() -> FileResponse:
    return FileResponse(_INDEX)
