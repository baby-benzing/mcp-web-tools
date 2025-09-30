"""Web fetch tool for retrieving and extracting content from URLs."""

import os
from typing import Any

import httpx
import trafilatura
from bs4 import BeautifulSoup
from pypdf import PdfReader

from ..utils.cache import get_cache
from ..utils.validators import validate_url


class FetchError(Exception):
    """Exception raised for fetch-related errors."""

    pass


async def web_fetch(
    url: str,
    extract_text: bool = True,
    include_metadata: bool = True,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Fetch and extract content from a web URL.

    Args:
        url: URL to fetch
        extract_text: Whether to extract clean text from HTML (default: True)
        include_metadata: Whether to include metadata like title, description (default: True)
        use_cache: Whether to use cached results if available

    Returns:
        Dictionary containing:
            - content_text: Extracted text content
            - content_type: MIME type of the content
            - title: Page title (HTML only, if include_metadata is True)
            - meta_description: Meta description (HTML only, if include_metadata is True)
            - links: List of links found (HTML only, if include_metadata is True)
            - status_code: HTTP status code
            - url: Final URL after any redirects

    Raises:
        FetchError: If the fetch fails or URL is invalid
    """
    # Validate URL
    is_valid, error_msg = validate_url(url)
    if not is_valid:
        raise FetchError(f"Invalid URL: {error_msg}")

    # Check cache
    cache_key = f"fetch:{url}:{extract_text}:{include_metadata}"
    if use_cache:
        cache = get_cache()
        cached_result = cache.get(cache_key)
        if cached_result is not None:
            return cached_result

    # Get max size from env or use default (10MB)
    max_size_mb = int(os.environ.get("MAX_FETCH_SIZE_MB", "10"))
    max_size_bytes = max_size_mb * 1024 * 1024

    # Get timeout from env or use default (30 seconds)
    timeout_seconds = int(os.environ.get("FETCH_TIMEOUT_SECONDS", "30"))

    # Fetch the URL
    async with httpx.AsyncClient(
        timeout=timeout_seconds,
        follow_redirects=True,
        limits=httpx.Limits(max_connections=10),
    ) as client:
        try:
            # Stream the response to check size
            async with client.stream("GET", url) as response:
                response.raise_for_status()

                # Check content length
                content_length = response.headers.get("content-length")
                if content_length and int(content_length) > max_size_bytes:
                    raise FetchError(
                        f"Content too large: {int(content_length) / 1024 / 1024:.2f}MB "
                        f"(max: {max_size_mb}MB)"
                    )

                # Read content in chunks to respect size limit
                content = b""
                async for chunk in response.aiter_bytes():
                    content += chunk
                    if len(content) > max_size_bytes:
                        raise FetchError(
                            f"Content exceeds size limit of {max_size_mb}MB during download"
                        )

                status_code = response.status_code
                final_url = str(response.url)
                content_type = response.headers.get("content-type", "").split(";")[0].strip()

        except httpx.HTTPError as e:
            raise FetchError(f"HTTP error fetching URL: {e}") from e
        except Exception as e:
            raise FetchError(f"Error fetching URL: {e}") from e

    # Process content based on type
    result = {
        "status_code": status_code,
        "url": final_url,
        "content_type": content_type,
    }

    if content_type == "application/pdf":
        result.update(_extract_pdf(content, include_metadata))
    elif "text/html" in content_type or "application/xhtml" in content_type:
        result.update(_extract_html(content, extract_text, include_metadata))
    elif "application/json" in content_type:
        result.update(_extract_json(content))
    elif "text/" in content_type:
        result.update(_extract_text(content))
    else:
        result["content_text"] = f"Unsupported content type: {content_type}"
        result["error"] = "Unsupported content type"

    # Cache the result
    if use_cache:
        cache = get_cache()
        cache.set(cache_key, result)

    return result


def _extract_html(content: bytes, extract_text: bool, include_metadata: bool) -> dict[str, Any]:
    """Extract content from HTML.

    Args:
        content: Raw HTML bytes
        extract_text: Whether to extract clean text
        include_metadata: Whether to extract metadata

    Returns:
        Dictionary with extracted content
    """
    result = {}

    # Use trafilatura for clean text extraction if requested
    if extract_text:
        extracted = trafilatura.extract(
            content,
            include_comments=False,
            include_tables=True,
            no_fallback=False,
        )
        result["content_text"] = extracted or ""
    else:
        # Just decode the HTML
        result["content_text"] = content.decode("utf-8", errors="ignore")

    # Extract metadata if requested
    if include_metadata:
        soup = BeautifulSoup(content, "lxml")

        # Title
        title_tag = soup.find("title")
        result["title"] = title_tag.get_text(strip=True) if title_tag else ""

        # Meta description
        meta_desc = soup.find("meta", attrs={"name": "description"})
        if not meta_desc:
            meta_desc = soup.find("meta", property="og:description")
        result["meta_description"] = meta_desc.get("content", "") if meta_desc else ""

        # Extract links
        links = []
        for link in soup.find_all("a", href=True):
            href = link.get("href", "")
            text = link.get_text(strip=True)
            if href:
                links.append({"href": href, "text": text})
        result["links"] = links[:50]  # Limit to first 50 links

    return result


def _extract_pdf(content: bytes, include_metadata: bool) -> dict[str, Any]:
    """Extract text from PDF.

    Args:
        content: Raw PDF bytes
        include_metadata: Whether to extract metadata

    Returns:
        Dictionary with extracted content
    """
    result = {}

    try:
        # Create a temporary file-like object
        from io import BytesIO

        pdf_file = BytesIO(content)
        reader = PdfReader(pdf_file)

        # Extract text from all pages
        text_parts = []
        for page in reader.pages:
            text_parts.append(page.extract_text())

        result["content_text"] = "\n\n".join(text_parts)

        # Extract metadata if requested
        if include_metadata:
            metadata = reader.metadata
            if metadata:
                result["title"] = metadata.get("/Title", "")
                result["meta_description"] = metadata.get("/Subject", "")
                result["author"] = metadata.get("/Author", "")

    except Exception as e:
        result["content_text"] = ""
        result["error"] = f"Failed to extract PDF: {e}"

    return result


def _extract_json(content: bytes) -> dict[str, Any]:
    """Extract JSON content.

    Args:
        content: Raw JSON bytes

    Returns:
        Dictionary with JSON content
    """
    try:
        import json

        decoded = content.decode("utf-8", errors="ignore")
        json_data = json.loads(decoded)
        # Pretty print the JSON
        result = {"content_text": json.dumps(json_data, indent=2)}
    except Exception as e:
        result = {
            "content_text": content.decode("utf-8", errors="ignore"),
            "error": f"Failed to parse JSON: {e}",
        }

    return result


def _extract_text(content: bytes) -> dict[str, Any]:
    """Extract plain text content.

    Args:
        content: Raw text bytes

    Returns:
        Dictionary with text content
    """
    return {"content_text": content.decode("utf-8", errors="ignore")}
