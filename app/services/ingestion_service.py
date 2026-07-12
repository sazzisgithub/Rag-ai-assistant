"""
Runs the full pipeline for a newly uploaded document:

file on disk -> extract text -> split into chunks -> create embeddings
-> store embeddings in ChromaDB -> update the document's status in Postgres

This runs in a FastAPI BackgroundTask right after upload, so the
upload endpoint responds immediately and the user sees "processing"
then "ready" a few seconds later.
"""

from sqlalchemy.orm import Session

from app.models.document import Document
from app.repositories import document_repository
from app.services import document_loader, chunking, embedding_service, vector_store
from app.utils.logger import logger


def process_document(db: Session, document: Document) -> None:
    try:
        logger.info(f"Processing document {document.id}: {document.filename}")

        # 1. Extract raw text
        text = document_loader.load_document_text(document.file_path, document.file_type)

        # 2. Split into chunks
        chunks = chunking.chunk_text(text)
        if not chunks:
            raise ValueError("Document produced no usable text chunks.")

        # 3. Create embeddings for each chunk
        embeddings = embedding_service.embed_texts(chunks)

        # 4. Store in the vector database
        vector_store.add_chunks(
            user_id=document.user_id,
            document_id=document.id,
            document_name=document.filename,
            chunks=chunks,
            embeddings=embeddings,
        )

        # 5. Mark as ready
        document_repository.update_document_status(db, document, status="ready", chunk_count=len(chunks))
        logger.info(f"Document {document.id} is ready ({len(chunks)} chunks)")

    except Exception as e:
        logger.error(f"Failed to process document {document.id}: {e}")
        document_repository.update_document_status(db, document, status="failed", error_message=str(e))
