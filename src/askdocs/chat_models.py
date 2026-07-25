from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from askdocs.config import get_settings


class ChatModel(ABC):
    """Streams an answer token by token, given a system prompt and the user's message."""

    @abstractmethod
    def stream(self, system: str, user: str) -> AsyncIterator[str]: ...


class FakeChatModel(ChatModel):
    """Deterministic canned answer, streamed word by word. Proves the streaming path
    without an API key; it does not actually reason over the context (that needs a real model).
    """

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        answer = (
            "This is a local placeholder answer. Configure the openai provider for real replies."
        )
        for word in answer.split():
            yield word + " "


class OpenAIChatModel(ChatModel):
    def __init__(self, api_key: str, model: str) -> None:
        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        stream = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta


def get_chat_model() -> ChatModel:
    settings = get_settings()
    if settings.chat_provider == "openai":
        if not settings.openai_api_key:
            raise RuntimeError("ASKDOCS_OPENAI_API_KEY is required for the openai provider")
        return OpenAIChatModel(settings.openai_api_key, settings.chat_model)
    return FakeChatModel()
