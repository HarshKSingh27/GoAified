"""Document extraction, cleaning, and chunking for HR/IT policy documents."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
from pypdf import PdfReader


SECTION_PATTERN = re.compile(r"(Section\s+\d+\s*:\s*[^\n\r]+)", re.IGNORECASE)
DISCLAIMER_PATTERN = re.compile(
    r"FICTIONAL\s+DEMONSTRATION\s+POLICY[\s\S]*?not\s+represent\s+real\s+company\s+policies\.",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class DocumentChunk:
    """A single cleaned text chunk with source attribution metadata."""

    chunk_id: str
    text: str
    source: str
    category: str
    page: int
    section: str
    chunk_index: int
    content_hash: str


def clean_text(raw_text: str) -> str:
    """Normalize whitespace, strip control chars, and remove repetitive PDF disclaimers."""
    text = raw_text.replace("\x00", " ")
    text = DISCLAIMER_PATTERN.sub("", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\r\n|\r", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pages_from_pdf(pdf_path: Path) -> List[tuple[int, str]]:
    """Extract (1-based page_number, cleaned_text) pairs from a PDF file."""
    reader = PdfReader(str(pdf_path))
    pages: List[tuple[int, str]] = []
    for idx, page in enumerate(reader.pages, start=1):
        raw = page.extract_text() or ""
        cleaned = clean_text(raw)
        if cleaned:
            pages.append((idx, cleaned))
    return pages


def extract_pages_from_text(text_path: Path) -> List[tuple[int, str]]:
    """Extract cleaned text from a plain text or markdown file as page 1."""
    raw = text_path.read_text(encoding="utf-8")
    cleaned = clean_text(raw)
    return [(1, cleaned)] if cleaned else []


def chunk_text(
    text: str,
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> List[str]:
    """Split text into overlapping character chunks respecting word boundaries."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and < chunk_size")

    if len(text) <= chunk_size:
        return [text]

    chunks: List[str] = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)
        if end < text_len:
            # Prefer breaking at paragraph boundary, then sentence boundary, then whitespace
            para_idx = text.rfind("\n\n", start + chunk_size // 3, end)
            if para_idx != -1:
                end = para_idx + 2
            else:
                sent_idx = text.rfind(". ", start + chunk_size // 3, end)
                if sent_idx != -1:
                    end = sent_idx + 1
                else:
                    space_idx = text.rfind(" ", start, end)
                    if space_idx != -1:
                        end = space_idx

        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)

        if end >= text_len:
            break
        next_start = max(end - chunk_overlap, start + 1)
        if next_start < text_len and text[next_start - 1] not in (" ", "\n"):
            ws_idx = text.find(" ", next_start, end)
            if ws_idx != -1:
                next_start = ws_idx + 1
        start = next_start

    return chunks


def _detect_section(text: str, fallback_section: str) -> str:
    """Find the most recent Section heading in the text."""
    matches = SECTION_PATTERN.findall(text)
    if matches:
        return matches[-1].strip()
    return fallback_section


def load_and_chunk_document(
    file_path: Path,
    category: str,
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> List[DocumentChunk]:
    """Load a PDF or text file and return deterministic DocumentChunk instances."""
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        pages = extract_pages_from_pdf(file_path)
    elif suffix in {".txt", ".md"}:
        pages = extract_pages_from_text(file_path)
    else:
        raise ValueError(f"Unsupported document format: {file_path.suffix}")

    all_chunks: List[DocumentChunk] = []
    current_section = "General"
    source_name = file_path.name

    for page_num, page_text in pages:
        page_chunks = chunk_text(
            page_text, chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        for chunk_idx, piece in enumerate(page_chunks):
            current_section = _detect_section(piece, current_section)
            chunk_id = f"{category}__{source_name}__p{page_num}__c{chunk_idx}"
            content_hash = hashlib.sha256(piece.encode("utf-8")).hexdigest()[:16]
            all_chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    text=piece,
                    source=source_name,
                    category=category,
                    page=page_num,
                    section=current_section,
                    chunk_index=chunk_idx,
                    content_hash=content_hash,
                )
            )

    return all_chunks


def load_documents_from_directory(
    documents_dir: Path,
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> List[DocumentChunk]:
    """Recursively load all supported policy documents from hr/ and it/ subdirectories."""
    if not documents_dir.exists():
        return []

    chunks: List[DocumentChunk] = []
    for path in sorted(documents_dir.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".pdf", ".txt", ".md"}:
            continue
        # Infer category from parent directory name (hr / it), default to general
        category = path.parent.name.lower() if path.parent != documents_dir else "general"
        chunks.extend(
            load_and_chunk_document(
                path,
                category=category,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )
        )
    return chunks
