def split_text(text: str, size: int, overlap: int) -> list[str]:
    """Split text into overlapping chunks of `size` words.

    Overlap keeps a thought that straddles a boundary intact in at least one chunk.
    """
    words = text.split()
    if not words:
        return []

    step = max(size - overlap, 1)
    chunks = []
    for start in range(0, len(words), step):
        chunk = " ".join(words[start : start + size])
        if chunk:
            chunks.append(chunk)
        if start + size >= len(words):
            break
    return chunks
