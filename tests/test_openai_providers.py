from types import SimpleNamespace as NS

from askdocs.chat_models import OpenAIChatModel
from askdocs.embeddings import OpenAIEmbedder

# These exercise our parsing of the OpenAI SDK's response shapes without a key or network,
# using mocks built to the real SDK surface (verified against openai==2.x: Embedding has
# .embedding/.index; a chat chunk has .choices[].delta.content).


async def test_openai_embedder_sorts_by_index() -> None:
    embedder = OpenAIEmbedder(api_key="sk-dummy", model="text-embedding-3-small")

    async def fake_create(model: str, input: list[str]):  # `input` mirrors the SDK kwarg
        # SDK does not guarantee arrival order; return reversed to prove we re-sort.
        return NS(data=[NS(embedding=[9.0], index=1), NS(embedding=[1.0], index=0)])

    embedder._client = NS(embeddings=NS(create=fake_create))

    assert await embedder.embed(["a", "b"]) == [[1.0], [9.0]]


async def test_openai_chat_skips_empty_deltas() -> None:
    chat = OpenAIChatModel(api_key="sk-dummy", model="gpt-4o-mini")

    async def fake_create(model: str, messages: list, stream: bool):
        async def gen():
            yield NS(choices=[NS(delta=NS(content="Hello"))])
            yield NS(choices=[NS(delta=NS(content=None))])  # SDK sends empty deltas
            yield NS(choices=[NS(delta=NS(content=" world"))])

        return gen()

    chat._client = NS(chat=NS(completions=NS(create=fake_create)))

    assert [delta async for delta in chat.stream("system", "user")] == ["Hello", " world"]
