"""
Document management routes.
Upload → extract → index into ChromaDB → list/delete.
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid
import logging

from app.db.database import get_db
from app.db.models import Document
from app.services.document_service import document_service
from app.services.rag_service import rag_service
from app.schemas.chat import DocumentUploadResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload and index a document for RAG.
    Steps: validate → save → extract text → chunk + embed → store in ChromaDB.
    """
    content = await file.read()

    # Validate
    ok, msg = document_service.validate_file(file.filename, len(content))
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    doc_id = str(uuid.uuid4())
    file_type = document_service.get_file_type(file.filename)

    # Save to disk
    file_path = await document_service.save_file(file.filename, content)

    # Extract text
    text = document_service.extract_text(file_path, file_type)
    if not text.strip():
        raise HTTPException(status_code=422, detail="Could not extract text from document")

    # Index in ChromaDB
    chunk_count = await rag_service.index_document(doc_id, file.filename, text)

    # Save metadata to PostgreSQL
    doc_record = Document(
        id=doc_id,
        filename=file.filename,
        file_path=file_path,
        file_type=file_type,
        file_size=len(content),
        chunk_count=chunk_count,
        is_indexed=True,
    )
    db.add(doc_record)
    await db.commit()

    logger.info(f"Document uploaded and indexed: {file.filename} ({chunk_count} chunks)")

    return DocumentUploadResponse(
        document_id=doc_id,
        filename=file.filename,
        chunk_count=chunk_count,
        status="indexed",
    )


@router.get("/documents")
async def list_documents(db: AsyncSession = Depends(get_db)):
    """List all indexed documents."""
    result = await db.execute(select(Document).order_by(Document.created_at.desc()))
    docs = result.scalars().all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "file_type": d.file_type,
            "file_size": d.file_size,
            "chunk_count": d.chunk_count,
            "is_indexed": d.is_indexed,
            "created_at": d.created_at.isoformat() if d.created_at else None,
        }
        for d in docs
    ]


@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str, db: AsyncSession = Depends(get_db)):
    """Delete document from DB and ChromaDB."""
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    await rag_service.delete_document(doc_id)
    await db.delete(doc)
    await db.commit()

    return {"message": f"Document {doc.filename} deleted successfully"}
