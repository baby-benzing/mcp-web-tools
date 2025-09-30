"""MCP server for web search and fetch tools."""

import os

from fastmcp import FastMCP

from .tools.fetch import FetchError, web_fetch
from .tools.search import SearchError, web_search

# Create the MCP server
mcp = FastMCP("mcp-web-tools")


@mcp.tool()
async def search_web(
    query: str,
    max_results: int = 10,
    search_type: str = "web",
) -> dict:
    """Search the web using Brave Search API with DuckDuckGo fallback.

    Args:
        query: Search query string (max 400 characters)
        max_results: Maximum number of results to return (1-100, default: 10)
        search_type: Type of search - "web" or "news" (default: "web")

    Returns:
        Dictionary containing search results with title, url, snippet, and published_date
    """
    try:
        result = await web_search(
            query=query,
            max_results=max_results,
            search_type=search_type,
            use_cache=os.environ.get("CACHE_ENABLED", "true").lower() == "true",
        )
        return result
    except SearchError as e:
        return {
            "error": str(e),
            "query": query,
            "results": [],
            "count": 0,
        }


@mcp.tool()
async def fetch_web(
    url: str,
    extract_text: bool = True,
    include_metadata: bool = True,
) -> dict:
    """Fetch and extract content from a web URL.

    Supports HTML, JSON, plain text, and PDF content types.
    Implements safety checks including timeout (30s) and size limits (10MB).

    Args:
        url: URL to fetch (must be http or https)
        extract_text: Extract clean text from HTML (default: True)
        include_metadata: Include title, description, links for HTML (default: True)

    Returns:
        Dictionary with content_text, content_type, status_code, and metadata if requested
    """
    try:
        result = await web_fetch(
            url=url,
            extract_text=extract_text,
            include_metadata=include_metadata,
            use_cache=os.environ.get("CACHE_ENABLED", "true").lower() == "true",
        )
        return result
    except FetchError as e:
        return {
            "error": str(e),
            "url": url,
            "content_text": "",
        }


def main():
    """Run the MCP server."""
    # Run the server
    mcp.run()


if __name__ == "__main__":
    main()
