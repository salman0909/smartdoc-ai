from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    APP_NAME: str = "SmartDoc AI"
    APP_ENV: str = "development"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"

    HOST: str = "0.0.0.0"
    PORT: int = 8000
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:80",
        "http://frontend-service:80",
    ]

    # PostgreSQL
    DATABASE_URL: str = "postgresql+asyncpg://smartdoc:smartdoc123@postgres-service:5432/smartdocdb"

    # ChromaDB
    CHROMA_HOST: str = "chromadb-service"
    CHROMA_PORT: int = 8001
    CHROMA_COLLECTION_NAME: str = "smartdoc_knowledge"

    # LLM Provider — switch between "anthropic" and "ollama"
    LLM_PROVIDER: str = "ollama"          # Change to "anthropic" to use Anthropic

    # Ollama settings (local, free, no key needed)
    OLLAMA_BASE_URL: str = "http://ollama-service:11434"
    OLLAMA_MODEL: str = "llama3.2:1b"

    # Anthropic settings (cloud, paid)
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-haiku-20240307"

    # Shared LLM settings
    MAX_TOKENS: int = 256
    TEMPERATURE: float = 0.7

    # RAG
    RAG_ENABLED: bool = True
    RAG_TOP_K: int = 3
    RAG_SIMILARITY_THRESHOLD: float = 0.6

    # Upload
    MAX_UPLOAD_SIZE_MB: int = 10
    UPLOAD_DIR: str = "/app/uploads"
    ALLOWED_DOC_TYPES: List[str] = ["pdf", "txt", "md", "docx"]
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
