from functools import lru_cache

import tiktoken

from askdocs.config import get_settings


@lru_cache
def _encoding(model: str) -> tiktoken.Encoding:
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        return tiktoken.get_encoding("cl100k_base")  # non-OpenAI model: use the common encoding


def split_text(text: str, size: int, overlap: int) -> list[str]:
    """Split text into overlapping chunks of `size` tokens.

    Tokens, not words: model input limits, pricing and prompt budgets are all counted
    in tokens, and words map to tokens very unevenly (English ~1:1, Russian ~1:3, code ~1:5).
    Overlap keeps a thought that straddles a boundary intact in at least one chunk.
    """
    encoding = _encoding(get_settings().embedding_model)
    tokens = encoding.encode(text)
    if not tokens:
        return []

    step = max(size - overlap, 1)
    chunks = []
    for start in range(0, len(tokens), step):
        chunks.append(encoding.decode(tokens[start : start + size]))
        if start + size >= len(tokens):
            break
    return chunks
