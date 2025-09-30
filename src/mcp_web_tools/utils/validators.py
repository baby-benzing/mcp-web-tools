"""Validation utilities for web tools."""

import re
from urllib.parse import urlparse


def validate_url(url: str) -> tuple[bool, str]:
    """Validate that a URL is safe and properly formatted.

    Args:
        url: URL string to validate

    Returns:
        Tuple of (is_valid, error_message). error_message is empty string if valid.
    """
    if not url or not isinstance(url, str):
        return False, "URL must be a non-empty string"

    # Check URL length
    if len(url) > 2048:
        return False, "URL exceeds maximum length of 2048 characters"

    # Parse URL
    try:
        parsed = urlparse(url)
    except Exception as e:
        return False, f"Invalid URL format: {e}"

    # Check scheme
    if parsed.scheme not in ["http", "https"]:
        return False, "URL must use http or https scheme"

    # Check for local/private addresses
    if not parsed.netloc:
        return False, "URL must have a valid domain"

    # Block local addresses
    local_patterns = [
        r"^localhost$",
        r"^127\.",
        r"^10\.",
        r"^172\.(1[6-9]|2[0-9]|3[01])\.",
        r"^192\.168\.",
        r"^169\.254\.",
        r"^::1$",
        r"^fc00:",
        r"^fe80:",
    ]

    hostname = parsed.hostname or ""
    for pattern in local_patterns:
        if re.match(pattern, hostname):
            return False, "Local/private IP addresses are not allowed"

    # Block file:// and other schemes
    if parsed.scheme == "file":
        return False, "File URLs are not allowed"

    return True, ""


def validate_search_query(query: str) -> tuple[bool, str]:
    """Validate a search query.

    Args:
        query: Search query string to validate

    Returns:
        Tuple of (is_valid, error_message). error_message is empty string if valid.
    """
    if not query or not isinstance(query, str):
        return False, "Query must be a non-empty string"

    # Strip whitespace
    query = query.strip()

    if not query:
        return False, "Query cannot be empty or only whitespace"

    if len(query) > 400:
        return False, "Query exceeds maximum length of 400 characters"

    return True, ""


def sanitize_query(query: str) -> str:
    """Sanitize a search query by removing or escaping special characters.

    Args:
        query: Query string to sanitize

    Returns:
        Sanitized query string
    """
    # Strip leading/trailing whitespace
    query = query.strip()

    # Replace multiple spaces with single space
    query = re.sub(r"\s+", " ", query)

    return query
