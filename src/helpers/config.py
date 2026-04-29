from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
from pathlib import Path

class Settings(BaseSettings):

    APP_NAME: str = "mini-RAG"
    APP_VERSION: str = "0.1"
    OPENAI_API_KEY: str = ""

    OPENAI_API_URL: str = ""
    LLM_PROVIDER: str = "OPENAI"
    EMBEDDING_PROVIDER: str = "SENTENCE_TRANSFORMERS"
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_SIZE: int = 1536
    SENTENCE_TRANSFORMER_MODEL: str = "all-MiniLM-L6-v2"
    GENERATION_MODEL: str = "gpt-4o-mini"
    INPUT_DAFAULT_MAX_CHARACTERS: int = 1000
    GENERATION_DAFAULT_MAX_TOKENS: int = 1000
    GENERATION_DAFAULT_TEMPERATURE: float = 0.1

    FILE_ALLOWED_TYPES: list[str] = ["text/plain", "text/csv", "application/pdf", "text/markdown"]
    FILE_MAX_SIZE: int = 10
    FILE_DEFAULT_CHUNK_SIZE: int = 512000

    STORE_PATH: str = "store"

    VECTOR_DB_PROVIDER: str = "PGVECTOR"
    POSTGRESQL_URL: str = "postgresql://postgres:postgres@localhost:5432/minirag"
    VECTOR_DB_DISTANCE_METHOD: str = "cosine"
    VECTOR_DB_PGVEC_INDEX_THRESHOLD: int = 100

    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def store_chunks_path(self) -> Path:
        return Path(self.STORE_PATH) / "chunks"

    @property
    def store_embeddings_path(self) -> Path:
        return Path(self.STORE_PATH) / "embeddings"

def get_settings():
    return Settings()