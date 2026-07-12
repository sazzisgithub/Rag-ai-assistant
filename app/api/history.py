from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.repositories import chat_repository
from app.schemas.chat import ChatMessageOut
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("", response_model=list[ChatMessageOut])
def get_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return chat_repository.get_history_for_user(db, current_user.id)
