"""
SQLAlchemy ORM models.
Tables: sessions, messages, documents
"""

from sqlalchemy import (
    Column, String, Text, DateTime, Integer,
    ForeignKey, Boolean, Float, JSON
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import uuid


def gen_uuid():
    return str(uuid.uuid4())


class Session(Base):
    __tablename__ = "sessions"

    id         = Column(String(36), primary_key=True, default=gen_uuid)
    title      = Column(String(255), nullable=False, default="New Chat")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_active  = Column(Boolean, default=True)
    metadata_  = Column("metadata", JSON, default=dict)

    messages   = relationship("Message", back_populates="session",
                              cascade="all, delete-orphan",
                              order_by="Message.created_at")


class Message(Base):
    __tablename__ = "messages"

    id         = Column(String(36), primary_key=True, default=gen_uuid)
    session_id = Column(String(36), ForeignKey("sessions.id", ondelete="CASCADE"),
                        nullable=False)
    role       = Column(String(20), nullable=False)   # "user" | "assistant"
    content    = Column(Text, nullable=False)
    provider   = Column(String(50))                   # which LLM answered
    model      = Column(String(100))
    tokens_used= Column(Integer, default=0)
    rag_used   = Column(Boolean, default=False)       # was RAG context injected?
    sources    = Column(JSON, default=list)           # doc chunks cited
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session    = relationship("Session", back_populates="messages")


class Document(Base):
    __tablename__ = "documents"

    id          = Column(String(36), primary_key=True, default=gen_uuid)
    filename    = Column(String(255), nullable=False)
    file_path   = Column(String(500), nullable=False)
    file_type   = Column(String(20))
    file_size   = Column(Integer)
    chunk_count = Column(Integer, default=0)
    is_indexed  = Column(Boolean, default=False)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    metadata_   = Column("metadata", JSON, default=dict)
