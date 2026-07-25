import json
from collections.abc import AsyncIterator

from askdocs.chat_models import get_chat_model
from askdocs.services.retrieval import Retrieved

_SYSTEM_TEMPLATE = (
    "You are a support assistant. Answer ONLY using the numbered fragments below. "
    "Cite fragments like [1]. If the answer is not in the fragments, say you do not know.\n\n"
    "Fragments:\n{context}"
)


def build_system_prompt(chunks: list[Retrieved]) -> str:
    context = "\n\n".join(
        f"[{i + 1}] ({c.filename}#{c.ordinal}) {c.text}" for i, c in enumerate(chunks)
    )
    return _SYSTEM_TEMPLATE.format(context=context or "(no relevant fragments found)")


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload)}\n\n"


async def stream_answer(chunks: list[Retrieved], question: str) -> AsyncIterator[str]:
    """Yield SSE events: the answer token by token, then deterministic citations.

    Takes chunks already retrieved (with a live DB session in the endpoint), so this
    generator never touches the database while the response streams.
    """
    model = get_chat_model()
    system = build_system_prompt(chunks)

    async for delta in model.stream(system, question):
        yield _sse({"delta": delta})

    yield _sse(
        {
            "citations": [
                {
                    "chunk_id": str(c.chunk_id),
                    "document_id": str(c.document_id),
                    "filename": c.filename,
                    "ordinal": c.ordinal,
                    "score": c.score,
                }
                for c in chunks
            ]
        }
    )
