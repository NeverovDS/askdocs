from askdocs import embeddings
from askdocs.config import Settings


def test_get_embedder_pins_collection_model(monkeypatch) -> None:
    # With the openai provider, the embedder must use the model it is given (the collection's),
    # and fall back to the configured default only when none is passed.
    monkeypatch.setattr(
        embeddings,
        "get_settings",
        lambda: Settings(embedding_provider="openai", openai_api_key="sk-test"),
    )

    pinned = embeddings.get_embedder("text-embedding-3-large")
    assert isinstance(pinned, embeddings.OpenAIEmbedder)
    assert pinned._model == "text-embedding-3-large"

    default = embeddings.get_embedder()
    assert default._model == "text-embedding-3-small"
