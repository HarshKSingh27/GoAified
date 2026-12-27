"""Ingest HR and IT policy PDFs from documents/ into ChromaDB using local embeddings."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.core.config import get_settings
from app.rag.embeddings import get_embedding_provider
from app.rag.ingestion import load_documents_from_directory
from app.rag.vector_store import ChromaVectorStore


def main() -> None:
    """Load, chunk, embed, and upsert all policy documents into ChromaDB."""
    settings = get_settings()
    docs_dir = ROOT_DIR / "documents"
    chunks = load_documents_from_directory(
        docs_dir,
        chunk_size=settings.rag_chunk_size,
        chunk_overlap=settings.rag_chunk_overlap,
    )
    if not chunks:
        print(f"No documents found in {docs_dir}")
        return

    print(f"Loaded {len(chunks)} chunks from {docs_dir}")
    embedder = get_embedding_provider()
    embeddings = embedder.embed_documents([c.text for c in chunks])
    print(f"Generated {len(embeddings)} embeddings (dim={len(embeddings[0])}).")

    store = ChromaVectorStore()
    upserted = store.upsert_chunks(chunks, embeddings)
    print(f"Upserted {upserted} chunks into ChromaDB collection '{store.collection_name}'.")
    print(f"Total collection count: {store.count()}")


if __name__ == "__main__":
    main()
