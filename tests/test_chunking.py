from askdocs.chunking import _encoding, split_text
from askdocs.embeddings import FakeEmbedder
from askdocs.models import EMBEDDING_DIM

ENCODING = _encoding("text-embedding-3-small")


def test_empty_text_yields_no_chunks() -> None:
    assert split_text("", size=10, overlap=2) == []


def test_short_text_is_one_chunk() -> None:
    assert split_text("one two three", size=50, overlap=10) == ["one two three"]


def test_long_text_is_split_and_each_chunk_fits_the_token_budget() -> None:
    text = " ".join(f"word{i}" for i in range(500))

    chunks = split_text(text, size=100, overlap=20)

    assert len(chunks) > 1
    assert all(len(ENCODING.encode(chunk)) <= 100 for chunk in chunks)


def test_consecutive_chunks_overlap() -> None:
    tokens = ENCODING.encode(" ".join(f"word{i}" for i in range(500)))

    chunks = split_text(ENCODING.decode(tokens), size=100, overlap=20)

    tail_of_first = ENCODING.encode(chunks[0])[-20:]
    head_of_second = ENCODING.encode(chunks[1])[:20]
    assert tail_of_first == head_of_second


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
