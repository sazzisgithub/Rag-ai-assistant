"""
Splits a big block of text into smaller overlapping chunks.

Why overlap? So we don't lose context that falls right on the
boundary between two chunks. We try to break on paragraph/sentence
boundaries when possible, so chunks read naturally instead of being
cut off mid-word.
"""

from app.config import settings


def chunk_text(text: str, chunk_size: int | None = None, overlap: int | None = None) -> list[str]:
    chunk_size = chunk_size or settings.chunk_size
    overlap = overlap or settings.chunk_overlap

    if len(text) <= chunk_size:
        return [text.strip()] if text.strip() else []

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = start + chunk_size

        if end < text_length:
            # try to end the chunk on a nice boundary (paragraph, then sentence, then space)
            boundary = text.rfind("\n\n", start, end)
            if boundary == -1:
                boundary = text.rfind(". ", start, end)
            if boundary == -1:
                boundary = text.rfind(" ", start, end)
            if boundary != -1 and boundary > start:
                end = boundary + 1

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        # move the window forward, keeping some overlap with the previous chunk
        next_start = end - overlap
        start = next_start if next_start > start else end

    return chunks
