from askdocs.chunking import split_text
from askdocs.embeddings import FakeEmbedder
from askdocs.models import EMBEDDING_DIM


def test_empty_text_yields_no_chunks() -> None:
    assert split_text("", size=10, overlap=2) == []


def test_short_text_is_one_chunk() -> None:
    assert split_text("one two three", size=10, overlap=2) == ["one two three"]


def test_chunks_overlap() -> None:
    text = " ".join(str(i) for i in range(10))

    chunks = split_text(text, size=4, overlap=2)

    assert chunks[0] == "0 1 2 3"
    assert chunks[1] == "2 3 4 5"  # last two words repeat: that is the overlap


async def test_fake_embedder_is_deterministic_and_normalized() -> None:
    [vector] = await FakeEmbedder().embed(["refund policy"])

    assert len(vector) == EMBEDDING_DIM
    assert abs(sum(v * v for v in vector) - 1.0) < 1e-9  # unit length
    assert (await FakeEmbedder().embed(["refund policy"]))[0] == vector


async def test_similar_texts_are_closer_than_unrelated() -> None:
    vectors = await FakeEmbedder().embed(
        ["refund policy for payments", "refund policy for orders", "server uptime monitoring"]
    )

    def dot(a: list[float], b: list[float]) -> float:
        return sum(x * y for x, y in zip(a, b, strict=True))

    assert dot(vectors[0], vectors[1]) > dot(vectors[0], vectors[2])
