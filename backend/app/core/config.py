"""Environment-based application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "HR/IT Helpdesk AI Agent"
    app_env: str = "development"
    debug: bool = False
    log_level: str = "INFO"

    # Security & Auth
    auth_secret_key: str = "dev-secret-key-change-in-production"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Local LLM (Ollama)
    llm_provider: str = "ollama"  # "ollama" (default) or "openai" (optional)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    ollama_timeout_seconds: int = 60

    # Local Embeddings (SentenceTransformers)
    embedding_provider: str = "sentence_transformers"  # "sentence_transformers" or "openai"
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    model_cache_dir: str = "./model_cache"

    # Local Voice (Faster-Whisper STT & Piper TTS)
    voice_provider: str = "local"  # "local" (default) or "openai"
    whisper_model_size: str = "tiny.en"
    piper_voice_model: str = "en_US-lessac-medium"

    # Optional OpenAI fallback (not required at runtime)
    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    openai_stt_model: str = "whisper-1"
    openai_tts_model: str = "tts-1"
    openai_tts_voice: str = "alloy"
    openai_timeout_seconds: int = 30

    # Database
    database_url: str = (
        "postgresql+psycopg://helpdesk_user:helpdesk_pass@localhost:5432/helpdesk_db"
    )

    # ChromaDB & RAG
    chroma_persist_dir: str = "./chroma_data"
    chroma_collection_name: str = "company_policies"
    chroma_host: str = ""
    chroma_port: int = 8000
    rag_chunk_size: int = 800
    rag_chunk_overlap: int = 150
    rag_top_k: int = 4
    rag_similarity_threshold: float = Field(default=0.35, ge=0.0, le=1.0)

    # MCP
    mcp_server_name: str = "hr-it-helpdesk-mcp"
    mcp_transport: str = "stdio"

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        """Return True when running in production mode."""
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
