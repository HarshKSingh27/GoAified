"""Output validation guardrails: PII redaction and citation verification."""

from dataclasses import dataclass
from typing import List

from app.api.schemas import ResponseCategory, SourceCitation
from app.guardrails.pii import redact_pii
from app.rag.retriever import INSUFFICIENT_INFO_MESSAGE
from app.rag.vector_store import RetrievedChunk


@dataclass
class OutputValidationResult:
    """Validated final response and verified citations."""

    answer: str
    citations: List[SourceCitation]
    pii_redacted: bool
    category: ResponseCategory


def verify_citations(
    citations: List[SourceCitation], retrieved_chunks: List[RetrievedChunk]
) -> List[SourceCitation]:
    """Ensure every citation corresponds to an actually retrieved chunk."""
    if not citations or not retrieved_chunks:
        return []
    valid_sources = {(c.source, c.page) for c in retrieved_chunks}
    return [c for c in citations if (c.document, c.page) in valid_sources]


def validate_output(
    answer: str,
    citations: List[SourceCitation],
    retrieved_chunks: List[RetrievedChunk],
    category: ResponseCategory,
    pii_already_redacted: bool = False,
) -> OutputValidationResult:
    """Redact any PII from output and verify policy citations against retrieved evidence."""
    cleaned_answer, output_redacted = redact_pii(answer or "")
    any_redacted = pii_already_redacted or output_redacted

    verified_citations = verify_citations(citations, retrieved_chunks)

    if category == ResponseCategory.POLICY_RAG and not verified_citations:
        if INSUFFICIENT_INFO_MESSAGE not in cleaned_answer:
            cleaned_answer = INSUFFICIENT_INFO_MESSAGE
            category = ResponseCategory.INSUFFICIENT_INFO

    return OutputValidationResult(
        answer=cleaned_answer,
        citations=verified_citations,
        pii_redacted=any_redacted,
        category=category,
    )
