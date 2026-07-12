from sqlalchemy.orm import Session

from app.models.document import Document


def create_document(db: Session, user_id: int, filename: str, file_path: str, file_type: str) -> Document:
    doc = Document(
        user_id=user_id,
        filename=filename,
        file_path=file_path,
        file_type=file_type,
        status="processing",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def get_documents_for_user(db: Session, user_id: int) -> list[Document]:
    return (
        db.query(Document)
        .filter(Document.user_id == user_id)
        .order_by(Document.created_at.desc())
        .all()
    )


def get_document_by_id(db: Session, document_id: int, user_id: int) -> Document | None:
    return (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == user_id)
        .first()
    )


def update_document_status(
    db: Session, document: Document, status: str, chunk_count: int = 0, error_message: str | None = None
) -> Document:
    document.status = status
    document.chunk_count = chunk_count
    document.error_message = error_message
    db.commit()
    db.refresh(document)
    return document


def delete_document(db: Session, document: Document) -> None:
    db.delete(document)
    db.commit()
