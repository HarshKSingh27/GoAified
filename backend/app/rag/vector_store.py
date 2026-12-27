"""ChromaDB vector store wrapper with deduplicated re-ingestion and relevance filtering."""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import chromadb

from app.core.config import get_settings
from app.rag.ingestion import DocumentChunk


@dataclass(frozen=True)
class RetrievedChunk:
    """A retrieved policy chunk with similarity score and metadata."""

    chunk_id: str
    text: str
    source: str
    category: str
    page: int
    section: str
    similarity: float


class ChromaVectorStore:
    """Manages policy document embeddings in ChromaDB."""

    def __init__(
        self,
        persist_dir: Optional[str] = None,
        collection_name: Optional[str] = None,
        chroma_host: Optional[str] = None,
        chroma_port: Optional[int] = None,
        client: Optional[Any] = None,
    ) -> None:
        settings = get_settings()
        self.collection_name = collection_name or settings.chroma_collection_name
        host = chroma_host if chroma_host is not None else settings.chroma_host
        port = chroma_port if chroma_port is not None else settings.chroma_port
        directory = persist_dir or settings.chroma_persist_dir

        if client is not None:
            self.client = client
        elif host:
            self.client = chromadb.HttpClient(host=host, port=port)
        else:
            self.client = chromadb.PersistentClient(path=directory)

        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_chunks(
        self, chunks: List[DocumentChunk], embeddings: List[List[float]]
    ) -> int:
        """Upsert chunks without creating duplicates on re-ingestion."""
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length")
        if not chunks:
            return 0

        # Remove stale chunks for each source being re-ingested so chunk count changes cleanly
        sources = sorted({c.source for c in chunks})
        for source in sources:
            existing = self.collection.get(where={"source": source})
            existing_ids = existing.get("ids") or []
            if existing_ids:
                self.collection.delete(ids=existing_ids)

        ids = [c.chunk_id for c in chunks]
        documents = [c.text for c in chunks]
        metadatas: List[Dict[str, Any]] = [
            {
                "source": c.source,
                "category": c.category,
                "page": c.page,
                "section": c.section,
                "chunk_index": c.chunk_index,
                "content_hash": c.content_hash,
            }
            for c in chunks
        ]

        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return len(chunks)

    def query(
        self,
        query_embedding: List[float],
        top_k: int = 4,
        category: Optional[str] = None,
        similarity_threshold: float = 0.35,
    ) -> List[RetrievedChunk]:
        """Query ChromaDB with optional category filter and relevance threshold."""
        total = self.collection.count()
        if total == 0:
            return []

        where_filter: Optional[Dict[str, Any]] = (
            {"category": category.lower()} if category else None
        )
        n_results = min(top_k, total)

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        ids_list = (results.get("ids") or [[]])[0]
        docs_list = (results.get("documents") or [[]])[0]
        metas_list = (results.get("metadatas") or [[]])[0]
        dists_list = (results.get("distances") or [[]])[0]

        retrieved: List[RetrievedChunk] = []
        for chunk_id, doc, meta, dist in zip(
            ids_list, docs_list, metas_list, dists_list
        ):
            # Chroma cosine distance is in [0, 2]; similarity = 1 - distance
            similarity = max(0.0, min(1.0, 1.0 - float(dist)))
            if similarity < similarity_threshold:
                continue
            retrieved.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    text=doc,
                    source=str(meta.get("source", "unknown")),
                    category=str(meta.get("category", "general")),
                    page=int(meta.get("page", 1)),
                    section=str(meta.get("section", "General")),
                    similarity=round(similarity, 4),
                )
            )

        retrieved.sort(key=lambda c: c.similarity, reverse=True)
        return retrieved

    def count(self) -> int:
        """Return total number of chunks stored in the collection."""
        return self.collection.count()
