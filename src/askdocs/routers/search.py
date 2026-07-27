import uuid

from fastapi import APIRouter

from askdocs.deps import CurrentUser, SessionDep, owned_collection
from askdocs.schemas.search import SearchHit, SearchIn, SearchOut
from askdocs.services import retrieval

router = APIRouter(tags=["search"])


@router.post("/collections/{collection_id}/search")
async def search(
    collection_id: uuid.UUID, body: SearchIn, user: CurrentUser, session: SessionDep
) -> SearchOut:
    collection = await owned_collection(collection_id, user.id, session)
    hits = await retrieval.retrieve(
        session, collection_id, body.query, body.limit, collection.embedding_model
    )
    return SearchOut(results=[SearchHit(**hit.__dict__) for hit in hits])
