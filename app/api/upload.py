import os
import uuid

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db, SessionLocal
from app.models.user import User
from app.repositories import document_repository
from app.schemas.document import DocumentOut
from app.services.ingestion_service import process_document
from app.utils.deps import get_current_user
from app.utils.logger import logger

router = APIRouter(prefix="/api/documents", tags=["documents"])

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}


@router.post("/upload", response_model=DocumentOut)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    extension = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only PDF, DOCX and TXT files are supported.")

    # Save file to disk under a per-user folder, with a unique name to avoid collisions
    user_folder = os.path.join(settings.upload_dir, str(current_user.id))
    os.makedirs(user_folder, exist_ok=True)

    unique_name = f"{uuid.uuid4().hex}_{file.filename}"
    file_path = os.path.join(user_folder, unique_name)

    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)

    logger.info(f"Saved upload: {file_path} ({len(contents)} bytes)")

    # Create the DB record (status = "processing")
    document = document_repository.create_document(
        db, user_id=current_user.id, filename=file.filename, file_path=file_path, file_type=extension
    )

    # Process it (chunk + embed + store) in the background so the upload
    # request returns immediately
    background_tasks.add_task(process_document_task, document.id)

    return document


def process_document_task(document_id: int):
    """Wrapper that opens its own DB session for the background task."""
    db = SessionLocal()
    try:
        from app.models.document import Document

        document = db.query(Document).filter(Document.id == document_id).first()
        if document:
            process_document(db, document)
    finally:
        db.close()
