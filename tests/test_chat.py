import uuid

from askdocs.services.chat import build_system_prompt, stream_answer
from askdocs.services.retrieval import Retrieved


def _chunk(text: str, ordinal: int = 0) -> Retrieved:
    return Retrieved(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        filename="doc.txt",
        ordinal=ordinal,
        text=text,
        score=0.9,
    )


def test_prompt_numbers_and_labels_fragments() -> None:
    prompt = build_system_prompt([_chunk("refunds are final", 3)])

    assert "[1]" in prompt
    assert "doc.txt#3" in prompt
    assert "refunds are final" in prompt


def test_prompt_handles_no_chunks() -> None:
    assert "(no relevant fragments found)" in build_system_prompt([])


async def test_stream_emits_deltas_then_citations() -> None:
    chunk = _chunk("evidence must be submitted")

    events = [event async for event in stream_answer([chunk], "how to dispute")]

    assert all(event.startswith("data: ") and event.endswith("\n\n") for event in events)
    assert any('"delta"' in event for event in events)
    assert events[-1].count('"citations"') == 1
    assert str(chunk.chunk_id) in events[-1]  # citation carries the real chunk id
