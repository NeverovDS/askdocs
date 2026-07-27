import hashlib
import math
from abc import ABC, abstractmethod

from askdocs.config import get_settings
from askdocs.models import EMBEDDING_DIM


class Embedder(ABC):
    """One text batch in, one vector per text out — same order."""

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]: ...


class FakeEmbedder(Embedder):
    """Deterministic local embeddings: no API key, no cost, no network.

    Uses the hashing trick (bag of words hashed into buckets), so texts sharing
    words land close together — enough to exercise the pipeline and search.
    """

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    @staticmethod
    def _vector(text: str) -> list[float]:
        vector = [0.0] * EMBEDDING_DIM
        for word in text.lower().split():
            bucket = int(hashlib.md5(word.encode()).hexdigest(), 16) % EMBEDDING_DIM
            vector[bucket] += 1.0

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0.0:
            vector[0] = 1.0  # zero vectors have no direction: cosine would be undefined
            return vector
        return [value / norm for value in vector]


class OpenAIEmbedder(Embedder):
    def __init__(self, api_key: str, model: str) -> None:
        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    async def embed(self, texts: list[str]) -> list[list[float]]:
        response = await self._client.embeddings.create(model=self._model, input=texts)
        # `index` maps each vector back to its text: never trust arrival order
        return [item.embedding for item in sorted(response.data, key=lambda item: item.index)]


def get_embedder(model: str | None = None) -> Embedder:
    """Build the embedder. `model` pins a collection to the model its chunks were embedded
    with; it falls back to the configured default (used when a collection is first created).
    """
    settings = get_settings()
    if settings.embedding_provider == "openai":
        if not settings.openai_api_key:
            raise RuntimeError("ASKDOCS_OPENAI_API_KEY is required for the openai provider")
        return OpenAIEmbedder(settings.openai_api_key, model or settings.embedding_model)
    return FakeEmbedder()
