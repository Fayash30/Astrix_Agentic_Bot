from functools import lru_cache
from pathlib import Path
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    app_name: str = "Astrix - Enterprise IT Support Agentic RAG Assistant"
    app_env: str = "development"
    google_api_key: str = ""
    tavily_api_key: str = ""
    pinecone_api_key: str = ""
    pinecone_index_name: str = "fde-it-support-rag"
    pinecone_namespace: str = "company-it-kb"
    embedding_model: str = "llama-text-embed-v2"
    database_url: str = ""
    database_backend: Literal["sqlite", "postgres"] = "sqlite"
    google_model: str = "gemini-3.5-flash-lite"
    top_k: int = 4
    max_retries: int = 1
    admin_api_key: str = ""
    demo_password: str = ""
    session_secret: str = ""
    session_https_only: bool = False
    web_search_enabled: bool = False   
    max_upload_bytes: int = 10 * 1024 * 1024
    audit_db_path: str = str(BASE_DIR / "data" / "audit.db")
    upload_dir: str = str(BASE_DIR / "uploads") # Change to cloud in production
    sample_kb_dir: str = str(BASE_DIR / "data" / "sample_kb")
    guest_access_enabled: bool = True
    guest_question_limit: int = 5
    guest_daily_question_limit: int = 5
    access_db_path: str = str(
        BASE_DIR / "data" / "access.db"
    )
    model_config = SettingsConfigDict(env_file=str(BASE_DIR / ".env"), extra="ignore")




@lru_cache
def get_settings() -> Settings:
    return Settings()