"""
All app settings live here. They are read from environment variables
(which come from the .env file). This means we never hardcode secrets
like API keys directly in the code.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database — SQLite by default (a single file, zero setup).
    # Stored under data/app.db so it's easy to volume-mount in Docker.
    # To use PostgreSQL instead, set DATABASE_URL in .env, e.g.:
    # postgresql://rag_user:rag_password@localhost:5432/rag_db
    database_url: str = "sqlite:///./data/app.db"

    # JWT auth
    secret_key: str = "change-this-to-a-random-secret-key"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440  # 24 hours

    # Groq (free LLM provider)
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # Embeddings (local + free, no API key needed)
    embedding_model_name: str = "BAAI/bge-small-en-v1.5"

    # Storage
    upload_dir: str = "app/uploads"
    chroma_persist_dir: str = "chroma_db"

    # RAG tuning
    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k_results: int = 4

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


# Single shared settings object used everywhere in the app
settings = Settings()
