"""Deterministic intent classification and routing for the Helpdesk Agent."""

import re
from typing import Optional

EMPLOYEE_SPECIFIC_PATTERNS = [
    re.compile(r"\bmy\s+(leave|leaves|casual|sick|earned|balance|history|profile|details|department|designation|joining)\b", re.IGNORECASE),
    re.compile(r"\bhow\s+many\s+(casual|sick|earned)?\s*leaves?\s+(do\s+i|have\s+i)\b", re.IGNORECASE),
    re.compile(r"\b(check|show|get|view)\s+my\s+(leave|leaves|balance|history|profile|details)\b", re.IGNORECASE),
    re.compile(r"\bdo\s+i\s+have\s+(remaining|left|available)\b", re.IGNORECASE),
    re.compile(r"\bmy\s+remaining\s+leave\b", re.IGNORECASE),
]

POLICY_PATTERNS = [
    re.compile(r"\b(policy|policies|procedure|guidelines|rules|eligible|eligibility)\b", re.IGNORECASE),
    re.compile(r"\b(wfh|work\s+from\s+home|hybrid|remote)\b", re.IGNORECASE),
    re.compile(r"\b(carry\s+forward|carryover|encash|lapse)\b", re.IGNORECASE),
    re.compile(r"\b(vpn|password|reset|mfa|sso|acmeconnect|error\s+403|error\s+504)\b", re.IGNORECASE),
    re.compile(r"\b(attendance|working\s+hours|late\s+arrival|conduct|device\s+security|encryption|usb|lost\s+device)\b", re.IGNORECASE),
    re.compile(r"\b(can\s+i|can\s+unused|how\s+do\s+i|what\s+is\s+the)\b", re.IGNORECASE),
]

IT_CATEGORY_HINTS = re.compile(
    r"\b(vpn|password|reset|mfa|sso|acmeconnect|device|laptop|encryption|usb|error\s+403|error\s+504|it\s+support)\b",
    re.IGNORECASE,
)
HR_CATEGORY_HINTS = re.compile(
    r"\b(leave|leaves|wfh|work\s+from\s+home|hybrid|attendance|working\s+hours|conduct|carry\s+forward)\b",
    re.IGNORECASE,
)


def classify_route(query: str, authenticated_employee_id: Optional[str]) -> str:
    """Deterministically route queries to mcp, rag, mixed, or auth_required."""
    is_employee = any(p.search(query) for p in EMPLOYEE_SPECIFIC_PATTERNS)
    is_policy = any(p.search(query) for p in POLICY_PATTERNS)

    if is_employee and is_policy:
        route = "mixed"
    elif is_employee:
        route = "mcp"
    else:
        route = "rag"

    if route in {"mcp", "mixed"} and not authenticated_employee_id:
        return "auth_required"

    return route


def infer_policy_category(query: str) -> Optional[str]:
    """Infer metadata category ('hr' or 'it') for ChromaDB filtering."""
    is_it = bool(IT_CATEGORY_HINTS.search(query))
    is_hr = bool(HR_CATEGORY_HINTS.search(query))
    if is_it and not is_hr:
        return "it"
    if is_hr and not is_it:
        return "hr"
    return None
