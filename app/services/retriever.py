"""
Given a user's question, this finds the most relevant chunks
from that user's documents in ChromaDB.
"""

from app.config import settings
from app.services import embedding_service, vector_store


def retrieve_relevant_chunks(user_id: int, query: str, document_id: int | None = None) -> list[dict]:
    query_embedding = embedding_service.embed_query(query)
    chunks = vector_store.query_chunks(
        user_id=user_id,
        query_embedding=query_embedding,
        top_k=settings.top_k_results,
        document_id=document_id,
    )
    return chunks
