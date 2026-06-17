"""
Pydantic schemas for request/response validation.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=4000)
    use_rag: bool = True
    stream: bool = True

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "abc-123",
                "message": "What is our leave policy?",
                "use_rag": True,
                "stream": True,
            }
        }


class ChatSource(BaseModel):
    document: str
    chunk: str
    score: float


class ChatResponse(BaseModel):
    session_id: str
    message_id: str
    content: str
    provider: str
    model: str
    rag_used: bool
    sources: List[ChatSource] = []
    created_at: datetime


class SessionCreate(BaseModel):
    title: str = "New Chat"


class SessionResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    message_count: int = 0


class MessageResponse(BaseModel):
    id: str
    role: str
    content: str
    provider: Optional[str]
    rag_used: bool
    sources: List[ChatSource] = []
    created_at: datetime


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    chunk_count: int
    status: str
