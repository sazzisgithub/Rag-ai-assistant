"""
This is the only file that talks to ChromaDB directly.

Multi-tenancy: each user gets their own ChromaDB "collection"
(collection name = "user_<id>"), so one user's documents are never
visible when searching another user's documents.
"""

import chromadb
from chromadb.config import Settings

from app.config import settings
from app.utils.logger import logger

_client = None


def get_chroma_client():
    global _client
    if _client is None:
        # anonymized_telemetry=False stops ChromaDB from trying to phone
        # home usage stats. Without this, a version mismatch between
        # chromadb and its "posthog" dependency prints harmless but noisy
        # "Failed to send telemetry event" warnings on every request.
        _client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=Settings(anonymized_telemetry=False),
        )
    return _client


def get_user_collection(user_id: int):
    client = get_chroma_client()
    collection_name = f"user_{user_id}"
    return client.get_or_create_collection(name=collection_name)


def add_chunks(
    user_id: int,
    document_id: int,
    document_name: str,
    chunks: list[str],
    embeddings: list[list[float]],
) -> None:
    collection = get_user_collection(user_id)

    ids = [f"doc{document_id}_chunk{i}" for i in range(len(chunks))]
    metadatas = [
        {"document_id": document_id, "document_name": document_name, "chunk_index": i}
        for i in range(len(chunks))
    ]

    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=chunks,
        metadatas=metadatas,
    )
    logger.info(f"Stored {len(chunks)} chunks in ChromaDB for user {user_id}, document {document_id}")


def query_chunks(
    user_id: int,
    query_embedding: list[float],
    top_k: int = 4,
    document_id: int | None = None,
) -> list[dict]:
    collection = get_user_collection(user_id)

    if collection.count() == 0:
        return []

    where_filter = {"document_id": document_id} if document_id else None

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        where=where_filter,
    )

    chunks = []
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    for text, meta in zip(documents, metadatas):
        chunks.append(
            {
                "text": text,
                "document_id": meta.get("document_id"),
                "document_name": meta.get("document_name"),
            }
        )
    return chunks


def delete_document_chunks(user_id: int, document_id: int) -> None:
    collection = get_user_collection(user_id)
    collection.delete(where={"document_id": document_id})
    logger.info(f"Deleted chunks for document {document_id} (user {user_id})")
