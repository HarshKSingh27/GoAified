"""Phase 2 tests: Policy PDF ingestion, ChromaDB deduplication, threshold, and RAG."""

import hashlib
from pathlib import Path
from typing import List
import chromadb
from fastapi.testclient import TestClient

from app.main import app
from app.rag.ingestion import load_documents_from_directory
from app.rag.retriever import INSUFFICIENT_INFO_MESSAGE, RAGService
from app.rag.vector_store import ChromaVectorStore

DOCUMENTS_DIR = Path(__file__).resolve().parents[2] / "documents"


class DeterministicTestEmbedder:
    """Bag-of-keywords + hash embedding provider for deterministic offline tests."""

    KEYWORDS = [
        "wfh",
        "work from home",
        "hybrid",
        "casual",
        "leave",
        "carry forward",
        "earned",
        "sick",
        "vpn",
        "password",
        "reset",
        "mfa",
        "attendance",
        "device",
        "encryption",
        "conduct",
    ]

    def _embed(self, text: str) -> List[float]:
        lowered = text.lower()
        vec = [1.0 if kw in lowered else 0.0 for kw in self.KEYWORDS]
        # Add 4 deterministic hash dims so non-keyword texts still have unit vectors
        digest = hashlib.sha256(lowered.encode("utf-8")).digest()
        for i in range(4):
            vec.append((digest[i] / 255.0) * 0.1)
        norm = sum(x * x for x in vec) ** 0.5 or 1.0
        return [x / norm for x in vec]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._embed(text)


class StubLLMResponder:
    """Deterministic stub LLM responder for offline RAG tests."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        if "work from home" in user_prompt.lower() or "wfh" in user_prompt.lower():
            return "Eligible employees may Work From Home (WFH) up to 2 days per week with manager approval."
        if "casual" in user_prompt.lower() and "carry forward" in user_prompt.lower():
            return "Unused Casual Leave cannot be carried forward and lapses on December 31."
        if "vpn" in user_prompt.lower():
            return "Reset your VPN password via the IT Self-Service Portal using MFA verification."
        return "Grounded policy answer based on retrieved excerpts."


def _build_ephemeral_rag(threshold: float = 0.35) -> RAGService:
    client = chromadb.EphemeralClient()
    store = ChromaVectorStore(client=client, collection_name="test_policies")
    embedder = DeterministicTestEmbedder()
    chunks = load_documents_from_directory(DOCUMENTS_DIR, chunk_size=700, chunk_overlap=100)
    embeddings = embedder.embed_documents([c.text for c in chunks])
    store.upsert_chunks(chunks, embeddings)
    return RAGService(
        vector_store=store,
        embedding_provider=embedder,
        llm_responder=StubLLMResponder(),
        similarity_threshold=threshold,
        top_k=4,
    )


def test_list_policies_endpoint_returns_seven_pdfs() -> None:
    """GET /api/policies lists all 7 generated HR/IT policy PDFs."""
    client = TestClient(app)
    resp = client.get("/api/policies")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 7
    filenames = {item["filename"] for item in data}
    assert "leave_policy.pdf" in filenames
    assert "work_from_home_policy.pdf" in filenames
    assert "vpn_troubleshooting.pdf" in filenames


def test_reingestion_does_not_create_duplicate_chunks() -> None:
    """Re-ingesting the same documents keeps the ChromaDB chunk count identical."""
    client = chromadb.EphemeralClient()
    store = ChromaVectorStore(client=client, collection_name="dedup_test")
    embedder = DeterministicTestEmbedder()
    chunks = load_documents_from_directory(DOCUMENTS_DIR, chunk_size=700, chunk_overlap=100)
    embeddings = embedder.embed_documents([c.text for c in chunks])

    store.upsert_chunks(chunks, embeddings)
    first_count = store.count()
    assert first_count == len(chunks)

    # Re-ingest
    store.upsert_chunks(chunks, embeddings)
    second_count = store.count()
    assert second_count == first_count


def test_rag_wfh_policy_returns_verified_citation() -> None:
    """RAG answers WFH policy question with work_from_home_policy.pdf citation."""
    rag = _build_ephemeral_rag(threshold=0.30)
    result = rag.answer_question("What is the WFH policy?", category="hr")
    assert result.insufficient_info is False
    assert "2 days per week" in result.answer
    assert len(result.citations) >= 1
    assert any(c.document == "work_from_home_policy.pdf" for c in result.citations)


def test_rag_metadata_filtering_separates_hr_and_it() -> None:
    """Category metadata filter restricts retrieval to HR or IT documents."""
    rag = _build_ephemeral_rag(threshold=0.30)
    it_chunks = rag.retrieve("How do I reset my VPN password?", category="it")
    assert len(it_chunks) >= 1
    assert all(c.category == "it" for c in it_chunks)


def test_rag_threshold_enforces_insufficient_info_response() -> None:
    """When similarity threshold is unmet, RAG returns the exact insufficient info message."""
    rag = _build_ephemeral_rag(threshold=0.99)
    result = rag.answer_question("Does the company provide free Mars shuttle tickets?")
    assert result.insufficient_info is True
    assert result.answer == INSUFFICIENT_INFO_MESSAGE
    assert result.citations == []
