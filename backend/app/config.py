from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    app_name: str = "RAG Freshness Monitor"
    app_env: str = "development"
    backend_port: int = 8000

    database_url: str = f"sqlite:///{BASE_DIR / 'data' / 'rag_freshness.db'}"

    vector_db: str = "chroma"
    chroma_persist_dir: str = str(BASE_DIR / "data" / "chroma_db")
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    llm_provider: str = "groq"
    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"

    jwt_secret: str = "change_this_secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    frontend_url: str = "http://localhost:5173"
    cors_origins: str | None = None
    upload_dir: str = str(BASE_DIR / "uploads")

    model_config = SettingsConfigDict(
        env_file=(BASE_DIR / ".env", Path.cwd() / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.chroma_persist_dir).mkdir(parents=True, exist_ok=True)
    if settings.database_url.startswith("sqlite:///"):
        Path(settings.database_url.replace("sqlite:///", "")).parent.mkdir(
            parents=True, exist_ok=True
        )
    return settings


settings = get_settings()
