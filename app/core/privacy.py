
import re


SENSITIVE_PATTERNS = [
    # Email addresses
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",

    # IPv4 addresses
    r"\b(?:\d{1,3}\.){3}\d{1,3}\b",

    # Credential assignments
    r"\b(?:password|passwd|pwd|api[_ -]?key|"
    r"secret|token|otp|mfa[_ -]?code)"
    r"\s*(?:=|:)\s*\S+",

    # Bearer tokens
    r"\bBearer\s+[A-Za-z0-9._~+/-]+=*",

    # URLs
    r"https?://[^\s]+",

    # Internal domain names
    r"\b[\w.-]+\.(?:local|internal|corp|lan)\b",
]


def contains_sensitive_data(text: str) -> bool:

    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in SENSITIVE_PATTERNS
    )


def prepare_public_query(text: str) -> str | None:

    query = " ".join(text.split())

    if not query or len(query) > 500:
        return None

    if contains_sensitive_data(query):
        return None

    query = re.sub(
        r"\bAltrais Solutions\b",
        "company",
        query,
        flags=re.IGNORECASE,
    )

    return query
