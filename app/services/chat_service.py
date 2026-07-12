"""
Handles a chat message end to end:

user question -> retrieve relevant chunks -> build prompt -> ask LLM
-> save both messages to Postgres -> return answer + sources
"""

import json

from sqlalchemy.orm import Session

from app.repositories import chat_repository
from app.services import retriever, prompt_builder, llm_service
from app.utils.logger import logger


def handle_chat(db: Session, user_id: int, query: str, document_id: int | None = None) -> dict:
    # 1. Save the user's message
    chat_repository.save_message(db, user_id=user_id, role="user", content=query)

    # 2. Retrieve relevant chunks from the user's documents
    chunks = retriever.retrieve_relevant_chunks(user_id=user_id, query=query, document_id=document_id)
    logger.info(f"Retrieved {len(chunks)} relevant chunks for user {user_id}")

    # 3. Build the prompt and call the LLM
    messages = prompt_builder.build_messages(query=query, chunks=chunks)
    answer = llm_service.generate_answer(messages)

    # 4. Prepare source info to show in the UI
    sources = [
        {"document_id": c["document_id"], "document_name": c["document_name"], "chunk_text": c["text"]}
        for c in chunks
    ]

    # 5. Save the assistant's reply (with sources as JSON so we can show them later)
    chat_repository.save_message(
        db, user_id=user_id, role="assistant", content=answer, sources=json.dumps(sources)
    )

    return {"answer": answer, "sources": sources}
