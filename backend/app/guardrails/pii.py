"""Deterministic PII detection and redaction."""

import re
from typing import Tuple

EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_PATTERN = re.compile(
    r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}(?!\w)"
)
SSN_PATTERN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
LONG_ID_PATTERN = re.compile(r"\b\d{9,12}\b")


def redact_pii(text: str) -> Tuple[str, bool]:
    """Redact emails, phone numbers, SSNs, and long personal ID numbers."""
    if not text:
        return text, False

    redacted = text
    changed = False

    for pattern, replacement in (
        (EMAIL_PATTERN, "[REDACTED_EMAIL]"),
        (SSN_PATTERN, "[REDACTED_ID]"),
        (PHONE_PATTERN, "[REDACTED_PHONE]"),
        (LONG_ID_PATTERN, "[REDACTED_ID]"),
    ):
        updated, count = pattern.subn(replacement, redacted)
        if count > 0:
            redacted = updated
            changed = True

    return redacted, changed
