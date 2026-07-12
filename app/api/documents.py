import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.repositories import document_repository
from app.schemas.document import DocumentOut
from app.services import vector_store
from app.utils.deps import get_current_user
from app.utils.logger import logger

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.get("", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return document_repository.get_documents_for_user(db, current_user.id)


@router.delete("/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    document = document_repository.get_document_by_id(db, document_id, current_user.id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    # remove its chunks from the vector database
    vector_store.delete_document_chunks(current_user.id, document.id)

    # remove the file from disk
    if os.path.exists(document.file_path):
        try:
            os.remove(document.file_path)
        except OSError as e:
            logger.error(f"Could not delete file {document.file_path}: {e}")

    # remove the row from Postgres
    document_repository.delete_document(db, document)

    return {"message": "Document deleted successfully"}
