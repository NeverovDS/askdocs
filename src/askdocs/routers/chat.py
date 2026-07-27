import uuid

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from askdocs.deps import CurrentUser, SessionDep, owned_collection
from askdocs.schemas.chat import ChatIn
from askdocs.services import chat, retrieval

router = APIRouter(tags=["chat"])


@router.post("/collections/{collection_id}/chat")
async def chat_endpoint(
    collection_id: uuid.UUID, body: ChatIn, user: CurrentUser, session: SessionDep
) -> StreamingResponse:
    collection = await owned_collection(collection_id, user.id, session)
    # Retrieve while the request's DB session is alive; streaming afterwards only calls the LLM.
    chunks = await retrieval.retrieve(
        session, collection_id, body.message, body.limit, collection.embedding_model
    )
    return StreamingResponse(
        chat.stream_answer(chunks, body.message), media_type="text/event-stream"
    )
