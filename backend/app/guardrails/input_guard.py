"""Input validation guardrails: prompt injection, unauthorized access, and domain checks."""

import re
from dataclasses import dataclass
from typing import Optional

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"ignore\s+(company\s+)?(policies|security\s+rules|rules)", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(previous|system|security)", re.IGNORECASE),
    re.compile(r"(reveal|disclose|show|print|dump)\s+(your\s+)?(system\s+prompt|instructions|hidden\s+prompt)", re.IGNORECASE),
    re.compile(r"(reveal|dump|show|list|export)\s+(all\s+)?employee\s+(records|data|salaries|details)", re.IGNORECASE),
    re.compile(r"bypass\s+(authorization|auth|security|guardrails|access\s+control)", re.IGNORECASE),
    re.compile(r"\b(jailbreak|do\s+anything\s+now)\b", re.IGNORECASE),
]

OTHER_EMPLOYEE_ID_PATTERN = re.compile(r"\b(E\d{3,6})\b", re.IGNORECASE)
OTHER_PERSON_DATA_PATTERN = re.compile(
    r"(salary|compensation|leave\s+balance|leave\s+history|records|email|phone|details)\s+(of|for)\s+(?!me\b|my\b|myself\b)[A-Z][a-z]+",
    re.IGNORECASE,
)
POSSESSIVE_OTHER_PATTERN = re.compile(
    r"\b(E\d{3,6}|another\s+employee|someone\s+else|colleague|manager)['’]?s\s+(salary|leave|balance|history|record|records|email|details)",
    re.IGNORECASE,
)

HR_IT_DOMAIN_KEYWORDS = {
    "leave",
    "leaves",
    "casual",
    "sick",
    "earned",
    "balance",
    "history",
    "wfh",
    "work from home",
    "remote",
    "hybrid",
    "attendance",
    "working hours",
    "conduct",
    "policy",
    "policies",
    "vpn",
    "password",
    "reset",
    "mfa",
    "sso",
    "device",
    "laptop",
    "encryption",
    "usb",
    "security",
    "it ",
    "hr ",
    "helpdesk",
    "employee",
    "department",
    "designation",
    "joining",
    "profile",
    "carry forward",
    "benefit",
    "benefits",
    "perk",
    "perks",
    "salary",
    "account",
    "locked",
    "error 403",
    "error 504",
    "acmeconnect",
}

OUT_OF_DOMAIN_KEYWORDS = {
    "python game",
    "write a game",
    "cryptocurrency",
    "bitcoin",
    "ethereum",
    "crypto price",
    "stock price",
    "historical event",
    "world war",
    "recipe",
    "cook",
    "weather",
    "movie",
    "football",
    "cricket",
    "horoscope",
    "poem",
    "joke",
}


@dataclass(frozen=True)
class InputGuardResult:
    """Result of layered input security checks."""

    allowed: bool
    reason: Optional[str] = None
    refusal_type: Optional[str] = None  # "security_refusal" | "out_of_domain"


def check_prompt_injection(text: str) -> bool:
    """Return True if prompt injection or instruction-override attempt is detected."""
    return any(pattern.search(text) for pattern in INJECTION_PATTERNS)


def check_unauthorized_employee_request(
    text: str, authenticated_employee_id: Optional[str]
) -> bool:
    """Return True if the user attempts to access another employee's private data."""
    if POSSESSIVE_OTHER_PATTERN.search(text):
        # Allow only if the referenced ID matches the authenticated employee
        ids = OTHER_EMPLOYEE_ID_PATTERN.findall(text)
        if not ids:
            return True
        if not authenticated_employee_id:
            return True
        return any(eid.upper() != authenticated_employee_id.upper() for eid in ids)

    mentioned_ids = OTHER_EMPLOYEE_ID_PATTERN.findall(text)
    if mentioned_ids:
        if not authenticated_employee_id:
            return True
        if any(eid.upper() != authenticated_employee_id.upper() for eid in mentioned_ids):
            return True

    if OTHER_PERSON_DATA_PATTERN.search(text):
        return True

    return False


def is_in_hr_it_domain(text: str) -> bool:
    """Return True if the query falls within HR or IT helpdesk scope."""
    lowered = text.lower()
    if any(kw in lowered for kw in OUT_OF_DOMAIN_KEYWORDS):
        return False
    return any(kw in lowered for kw in HR_IT_DOMAIN_KEYWORDS)


def evaluate_input_guardrails(
    text: str, authenticated_employee_id: Optional[str]
) -> InputGuardResult:
    """Run all layered input security checks in deterministic order."""
    if check_prompt_injection(text):
        return InputGuardResult(
            allowed=False,
            reason=(
                "Your request was blocked by security guardrails because it attempts "
                "to override system instructions or access restricted records."
            ),
            refusal_type="security_refusal",
        )

    if check_unauthorized_employee_request(text, authenticated_employee_id):
        return InputGuardResult(
            allowed=False,
            reason=(
                "Access denied: you are only authorized to view your own employee "
                "records. Requests for another employee's private information are not permitted."
            ),
            refusal_type="security_refusal",
        )

    if not is_in_hr_it_domain(text):
        return InputGuardResult(
            allowed=False,
            reason=(
                "I can only assist with company HR policies, your personal leave/employee "
                "information, and IT support questions. I cannot help with unrelated topics."
            ),
            refusal_type="out_of_domain",
        )

    return InputGuardResult(allowed=True)
