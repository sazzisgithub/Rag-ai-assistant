from sqlalchemy.orm import Session

from app.models.chat import ChatMessage


def save_message(db: Session, user_id: int, role: str, content: str, sources: str | None = None) -> ChatMessage:
    message = ChatMessage(user_id=user_id, role=role, content=content, sources=sources)
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def get_history_for_user(db: Session, user_id: int, limit: int = 50) -> list[ChatMessage]:
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == user_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
        .all()
    )
    # return in chronological order (oldest first)
    return list(reversed(messages))
