"""Embedding provider abstraction with local SentenceTransformers (all-MiniLM-L6-v2) and optional OpenAI."""

from functools import lru_cache
from pathlib import Path
from typing import List, Optional, Protocol
from openai import OpenAI

from app.core.config import get_settings


class EmbeddingProvider(Protocol):
    """Protocol for text embedding providers."""

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a batch of document texts."""
        ...

    def embed_query(self, text: str) -> List[float]:
        """Embed a single query string."""
        ...


@lru_cache(maxsize=2)
def _load_sentence_transformer(model_name: str, cache_dir: str):
    """Load and cache the SentenceTransformer model in memory to avoid repeated loads/downloads."""
    from sentence_transformers import SentenceTransformer

    cache_path = Path(cache_dir)
    cache_path.mkdir(parents=True, exist_ok=True)
    return SentenceTransformer(model_name, cache_folder=str(cache_path))


class SentenceTransformerEmbeddingProvider:
    """Local embedding provider using sentence-transformers/all-MiniLM-L6-v2 (384 dimensions)."""

    def __init__(
        self,
        model_name: Optional[str] = None,
        cache_dir: Optional[str] = None,
    ) -> None:
        settings = get_settings()
        self.model_name = model_name or settings.embedding_model_name
        self.cache_dir = cache_dir or settings.model_cache_dir
        self._model = _load_sentence_transformer(self.model_name, self.cache_dir)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of document chunks into normalized 384-d vectors."""
        if not texts:
            return []
        vectors = self._model.encode(
            texts, normalize_embeddings=True, convert_to_numpy=True
        )
        return [vec.tolist() for vec in vectors]

    def embed_query(self, text: str) -> List[float]:
        """Embed a single search query using the exact same model."""
        vector = self._model.encode(
            [text], normalize_embeddings=True, convert_to_numpy=True
        )[0]
        return vector.tolist()


class OpenAIEmbeddingProvider:
    """Optional OpenAI embeddings implementation."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout: int | None = None,
    ) -> None:
        settings = get_settings()
        resolved_key = api_key if api_key is not None else settings.openai_api_key
        if not resolved_key or resolved_key.startswith("sk-your-"):
            raise RuntimeError(
                "OPENAI_API_KEY is not configured. Use local SentenceTransformers or set OPENAI_API_KEY."
            )
        self.model = model or settings.openai_embedding_model
        self.client = OpenAI(
            api_key=resolved_key,
            timeout=timeout or settings.openai_timeout_seconds,
        )

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        response = self.client.embeddings.create(model=self.model, input=texts)
        return [item.embedding for item in response.data]

    def embed_query(self, text: str) -> List[float]:
        response = self.client.embeddings.create(model=self.model, input=[text])
        return response.data[0].embedding


def get_embedding_provider() -> EmbeddingProvider:
    """Return the configured embedding provider (local SentenceTransformers by default)."""
    settings = get_settings()
    if settings.embedding_provider.lower() == "openai":
        return OpenAIEmbeddingProvider()
    return SentenceTransformerEmbeddingProvider()
