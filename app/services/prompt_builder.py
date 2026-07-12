"""
Builds the final prompt we send to the LLM: system instructions +
the relevant chunks (context) + the user's actual question.
"""


def build_messages(query: str, chunks: list[dict]) -> list[dict]:
    if chunks:
        context_blocks = []
        for i, chunk in enumerate(chunks, start=1):
            context_blocks.append(
                f"[Source {i} - {chunk['document_name']}]\n{chunk['text']}"
            )
        context_text = "\n\n".join(context_blocks)

        system_prompt = (
            "You are a helpful AI assistant that answers questions using ONLY the "
            "provided document excerpts below. "
            "If the answer isn't in the excerpts, say you couldn't find it in the "
            "uploaded documents instead of making something up. "
            "When you use information from a source, mention it like [Source 1], [Source 2], etc.\n\n"
            f"--- DOCUMENT EXCERPTS ---\n{context_text}\n--- END OF EXCERPTS ---"
        )
    else:
        system_prompt = (
            "You are a helpful AI assistant. The user has not uploaded any documents yet, "
            "or no relevant information was found in their documents for this question. "
            "Let them know that, and answer generally only if you can do so helpfully."
        )

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": query},
    ]
