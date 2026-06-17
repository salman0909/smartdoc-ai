"""
Document Service — handles file upload, text extraction, and indexing.
Supports: PDF, TXT, MD, DOCX
"""

import os
import logging
import aiofiles
from pathlib import Path
from typing import Tuple

import PyPDF2
import docx as python_docx

from app.core.config import settings

logger = logging.getLogger(__name__)


class DocumentService:
    def __init__(self):
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    async def save_file(self, filename: str, content: bytes) -> str:
        """Save uploaded file to disk. Returns file path."""
        safe_name = Path(filename).name  # strip path traversal
        file_path = os.path.join(settings.UPLOAD_DIR, safe_name)
        async with aiofiles.open(file_path, "wb") as f:
            await f.write(content)
        logger.info(f"Saved file: {file_path} ({len(content)} bytes)")
        return file_path

    def extract_text(self, file_path: str, file_type: str) -> str:
        """Extract plain text from uploaded document."""
        text = ""
        try:
            if file_type == "pdf":
                text = self._extract_pdf(file_path)
            elif file_type in ("txt", "md"):
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read()
            elif file_type == "docx":
                text = self._extract_docx(file_path)
            else:
                logger.warning(f"Unsupported file type: {file_type}")
        except Exception as e:
            logger.error(f"Text extraction failed for {file_path}: {e}")
        return text

    def _extract_pdf(self, file_path: str) -> str:
        text_parts = []
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return "\n".join(text_parts)

    def _extract_docx(self, file_path: str) -> str:
        doc = python_docx.Document(file_path)
        return "\n".join(para.text for para in doc.paragraphs if para.text.strip())

    def get_file_type(self, filename: str) -> str:
        return Path(filename).suffix.lstrip(".").lower()

    def validate_file(self, filename: str, size_bytes: int) -> Tuple[bool, str]:
        """Validate file type and size before processing."""
        file_type = self.get_file_type(filename)
        if file_type not in settings.ALLOWED_DOC_TYPES:
            return False, f"File type '{file_type}' not allowed. Supported: {settings.ALLOWED_DOC_TYPES}"
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if size_bytes > max_bytes:
            return False, f"File too large. Max size: {settings.MAX_UPLOAD_SIZE_MB}MB"
        return True, "OK"


document_service = DocumentService()
