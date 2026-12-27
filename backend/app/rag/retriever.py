"""RAG retrieval and context-grounded answer generation service (Ollama local LLM + optional OpenAI)."""

from dataclasses import dataclass, field
from typing import List, Optional, Protocol
import httpx
from openai import OpenAI

from app.api.schemas import SourceCitation
from app.core.config import get_settings
from app.rag.embeddings import EmbeddingProvider, get_embedding_provider
from app.rag.vector_store import ChromaVectorStore, RetrievedChunk

INSUFFICIENT_INFO_MESSAGE = (
    "I couldn't find sufficient information in the available HR/IT policy documents "
    "to answer this question reliably."
)


class LLMUnavailableError(RuntimeError):
    """Raised when the configured LLM backend cannot be reached or times out."""


class LLMResponder(Protocol):
    """Protocol for generating grounded answers from retrieved context."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate text completion given system and user prompts."""
        ...


class OllamaLLMResponder:
    """Local LLM responder backed by Ollama /api/chat (e.g., qwen2.5:3b)."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_model
        self.timeout = timeout or settings.ollama_timeout_seconds

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Call Ollama /api/chat with deterministic temperature and graceful error handling."""
        payload = {
            "model": self.model,
            "stream": False,
            "options": {"temperature": 0.0},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(f"{self.base_url}/api/chat", json=payload)
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException as exc:
            raise LLMUnavailableError(
                f"Ollama timed out after {self.timeout}s while running model '{self.model}'."
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMUnavailableError(
                f"Failed to connect to Ollama at {self.base_url}: {exc}"
            ) from exc

        content = (data.get("message") or {}).get("content", "")
        return content.strip()


class OpenAILLMResponder:
    """Optional OpenAI Chat Completions responder."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None,
    ) -> None:
        settings = get_settings()
        resolved_key = api_key if api_key is not None else settings.openai_api_key
        if not resolved_key or resolved_key.startswith("sk-your-"):
            raise RuntimeError(
                "OPENAI_API_KEY is not configured. Use Ollama or set OPENAI_API_KEY."
            )
        self.model = model or settings.openai_chat_model
        self.client = OpenAI(
            api_key=resolved_key,
            timeout=timeout or settings.openai_timeout_seconds,
        )

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0.0,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return (response.choices[0].message.content or "").strip()


def get_llm_responder() -> LLMResponder:
    """Return the configured LLM responder (local Ollama by default)."""
    settings = get_settings()
    if settings.llm_provider.lower() == "openai":
        return OpenAILLMResponder()
    return OllamaLLMResponder()


@dataclass
class RAGResult:
    """Structured output from the RAG pipeline."""

    answer: str
    citations: List[SourceCitation] = field(default_factory=list)
    retrieved_chunks: List[RetrievedChunk] = field(default_factory=list)
    insufficient_info: bool = False


class RAGService:
    """End-to-end RAG retrieval and grounded answer service."""

    def __init__(
        self,
        vector_store: Optional[ChromaVectorStore] = None,
        embedding_provider: Optional[EmbeddingProvider] = None,
        llm_responder: Optional[LLMResponder] = None,
        similarity_threshold: Optional[float] = None,
        top_k: Optional[int] = None,
    ) -> None:
        settings = get_settings()
        self.vector_store = vector_store or ChromaVectorStore()
        self._embedding_provider = embedding_provider
        self._llm_responder = llm_responder
        self.similarity_threshold = (
            similarity_threshold
            if similarity_threshold is not None
            else settings.rag_similarity_threshold
        )
        self.top_k = top_k if top_k is not None else settings.rag_top_k

    @property
    def embedding_provider(self) -> EmbeddingProvider:
        if self._embedding_provider is None:
            self._embedding_provider = get_embedding_provider()
        return self._embedding_provider

    @property
    def llm_responder(self) -> LLMResponder:
        if self._llm_responder is None:
            self._llm_responder = get_llm_responder()
        return self._llm_responder

    def retrieve(
        self,
        query: str,
        category: Optional[str] = None,
        top_k: Optional[int] = None,
        threshold: Optional[float] = None,
    ) -> List[RetrievedChunk]:
        """Retrieve relevant policy chunks above the similarity threshold."""
        if not query.strip():
            return []
        query_embedding = self.embedding_provider.embed_query(query)
        return self.vector_store.query(
            query_embedding=query_embedding,
            top_k=top_k or self.top_k,
            category=category,
            similarity_threshold=(
                threshold if threshold is not None else self.similarity_threshold
            ),
        )

    def build_citations(self, chunks: List[RetrievedChunk]) -> List[SourceCitation]:
        """Build deduplicated, verified SourceCitation objects from retrieved chunks."""
        seen = set()
        citations: List[SourceCitation] = []
        for chunk in chunks:
            key = (chunk.source, chunk.section, chunk.page)
            if key in seen:
                continue
            seen.add(key)
            citations.append(
                SourceCitation(
                    document=chunk.source,
                    section=chunk.section,
                    page=chunk.page,
                    category=chunk.category,
                    relevance_score=chunk.similarity,
                )
            )
        return citations

    def answer_question(
        self, query: str, category: Optional[str] = None
    ) -> RAGResult:
        """Retrieve policy context and generate a grounded answer with citations."""
        chunks = self.retrieve(query=query, category=category)
        if not chunks:
            return RAGResult(
                answer=INSUFFICIENT_INFO_MESSAGE,
                citations=[],
                retrieved_chunks=[],
                insufficient_info=True,
            )

        context_blocks = []
        for idx, chunk in enumerate(chunks, start=1):
            context_blocks.append(
                f"[Excerpt {idx}] Source: {chunk.source} | {chunk.section} | Page {chunk.page}\n"
                f"{chunk.text}"
            )
        context_str = "\n\n".join(context_blocks)

        system_prompt = (
            "You are an HR/IT Helpdesk assistant. Answer the employee's question "
            "STRICTLY using the provided policy excerpts. Do not invent facts, numbers, "
            "or citations. If the excerpts do not contain enough information to answer "
            "reliably, reply with exactly:\n"
            f'"{INSUFFICIENT_INFO_MESSAGE}"'
        )
        user_prompt = (
            f"Policy Excerpts:\n{context_str}\n\n"
            f"Employee Question: {query}\n\n"
            "Provide a clear, concise answer grounded only in the excerpts above."
        )

        answer = self.llm_responder.generate(system_prompt, user_prompt)
        if INSUFFICIENT_INFO_MESSAGE.lower() in answer.lower():
            return RAGResult(
                answer=INSUFFICIENT_INFO_MESSAGE,
                citations=[],
                retrieved_chunks=chunks,
                insufficient_info=True,
            )

        citations = self.build_citations(chunks)
        return RAGResult(
            answer=answer,
            citations=citations,
            retrieved_chunks=chunks,
            insufficient_info=False,
        )
