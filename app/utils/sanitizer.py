"""
Input sanitization utilities for ZCQL query safety.

All user-supplied strings that end up in ZCQL queries MUST pass through
these functions before being interpolated.
"""

from __future__ import annotations

import re
from datetime import datetime

# SQL-like keywords/fragments that must never appear in user input
_DANGEROUS_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b(DROP|DELETE|INSERT|UPDATE|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE)\b", re.IGNORECASE),
    re.compile(r"--"),
    re.compile(r"/\*"),
    re.compile(r"\*/"),
    re.compile(r";"),
]

MAX_STRING_LENGTH = 500
MAX_SEARCH_LENGTH = 200


def sanitize_string(value: str, max_length: int = MAX_STRING_LENGTH) -> str:
    """
    Strip whitespace, remove dangerous SQL patterns, and enforce a length cap.

    Intended for general user-supplied strings (names, descriptions, etc.).
    """
    if not isinstance(value, str):
        return ""

    value = value.strip()

    for pattern in _DANGEROUS_PATTERNS:
        value = pattern.sub("", value)

    # Collapse any leftover multiple spaces.
    value = re.sub(r"\s{2,}", " ", value).strip()

    return value[:max_length]


def sanitize_query_param(value: str) -> str:
    """
    Sanitize a value that will be placed inside a ZCQL WHERE clause.

    Escapes single quotes (the only string delimiter in ZCQL) and removes
    dangerous keywords.
    """
    if not isinstance(value, str):
        return ""

    value = sanitize_string(value, max_length=MAX_STRING_LENGTH)
    # Escape single quotes by doubling them (standard SQL escaping).
    value = value.replace("'", "''")
    return value


def sanitize_search_term(value: str) -> str:
    """
    Prepare a value for use in a ZCQL ``LIKE`` clause.

    In Zoho Catalyst ZCQL, the wildcard character is ``*`` (asterisk).
    Escapes single quotes and wraps the term with ``*`` for partial matching.
    """
    if not isinstance(value, str):
        return ""

    value = sanitize_string(value, max_length=MAX_SEARCH_LENGTH)
    # Strip any existing raw wildcards to prevent query manipulation
    value = value.replace("*", "").replace("%", "")
    # Escape single quotes for ZCQL.
    value = value.replace("'", "''")
    return f"*{value}*"


def validate_date_format(value: str) -> bool:
    """Return ``True`` if *value* is a valid ``YYYY-MM-DD`` date string."""
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except (ValueError, TypeError):
        return False
