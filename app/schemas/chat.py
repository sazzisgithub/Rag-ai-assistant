from datetime import datetime
from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str
    document_id: int | None = None  # optional: restrict search to one document


class SourceChunk(BaseModel):
    document_name: str
    chunk_text: str
    document_id: int


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceChunk]


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    sources: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True
