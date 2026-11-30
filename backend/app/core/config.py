from typing import Annotated, Any
from pydantic import BeforeValidator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
import json

def parse_cors(v: Any) -> list[str] | str:
    """Parse a comma-separated string or a JSON array string into a list."""
    if isinstance(v, str) and not v.startswith("["):
        return [i.strip() for i in v.split(",")]
    elif isinstance(v, list) or isinstance(v, str):
        return v
    raise ValueError(v)

class Settings(BaseSettings):
    """
    Global application settings, parsed from the environment or .env file.
    """
    PROJECT_NAME: str = "Enterprise RAG Platform"
    API_V1_STR: str = "/api/v1"
    
    # CORS Configuration
    BACKEND_CORS_ORIGINS: Annotated[
        list[str] | str, BeforeValidator(parse_cors)
    ] = []
    
    # RAG Configuration
    CHROMA_DB_DIR: str = "./chroma_data"
    UPLOAD_DIR: str = "uploads"
    DATABASE_URL: str = "sqlite:///./enterprise_rag.db"
    EMBEDDING_MODEL: str = "models/gemini-embedding-001"
    CHROMA_COLLECTION_NAME: str = "gemini_embedding_001"
    GEMINI_CHAT_MODEL: str = "gemini-3.1-flash-lite"
    GEMINI_API_KEY: str = ""
    
    model_config = SettingsConfigDict(
        case_sensitive=True,
        env_file=(
            str(Path(__file__).resolve().parents[3] / ".env"),
            str(Path(__file__).resolve().parents[2] / ".env"),
        ),
        env_file_encoding="utf-8",
        extra="ignore",
    )

settings = Settings()
