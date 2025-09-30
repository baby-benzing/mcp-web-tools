"""Web search tool using Brave Search API with DuckDuckGo fallback."""

import os
from typing import Any

import httpx

from ..utils.cache import get_cache
from ..utils.validators import sanitize_query, validate_search_query


class SearchError(Exception):
    """Exception raised for search-related errors."""

    pass


async def web_search(
    query: str,
    max_results: int = 10,
    search_type: str = "web",
    use_cache: bool = True,
) -> dict[str, Any]:
    """Search the web using Brave Search API.

    Args:
        query: Search query string (max 400 characters)
        max_results: Maximum number of results to return (default: 10)
        search_type: Type of search - "web" or "news" (default: "web")
        use_cache: Whether to use cached results if available

    Returns:
        Dictionary containing:
            - results: List of search results with title, url, snippet, published_date
            - query: The original search query
            - count: Number of results returned

    Raises:
        SearchError: If the search fails or query is invalid
    """
    # Validate query
    is_valid, error_msg = validate_search_query(query)
    if not is_valid:
        raise SearchError(f"Invalid query: {error_msg}")

    # Sanitize query
    clean_query = sanitize_query(query)

    # Validate search_type
    if search_type not in ["web", "news"]:
        raise SearchError(f"Invalid search_type: {search_type}. Must be 'web' or 'news'")

    # Validate max_results
    if not isinstance(max_results, int) or max_results < 1 or max_results > 100:
        raise SearchError("max_results must be an integer between 1 and 100")

    # Check cache
    cache_key = f"search:{search_type}:{clean_query}:{max_results}"
    if use_cache:
        cache = get_cache()
        cached_result = cache.get(cache_key)
        if cached_result is not None:
            return cached_result

    # Try Brave Search API first
    brave_api_key = os.environ.get("BRAVE_SEARCH_API_KEY")

    result = None
    if brave_api_key:
        try:
            result = await _search_brave(clean_query, max_results, search_type, brave_api_key)
        except Exception as e:
            # If Brave fails, we'll try fallback
            print(f"Brave Search failed: {e}, trying fallback...")

    # Fallback to DuckDuckGo instant answers if Brave failed or no API key
    if result is None:
        try:
            result = await _search_duckduckgo(clean_query, max_results)
        except Exception as e:
            raise SearchError(f"All search methods failed. Last error: {e}") from e

    # Cache the result
    if use_cache:
        cache = get_cache()
        cache.set(cache_key, result)

    return result


async def _search_brave(
    query: str, max_results: int, search_type: str, api_key: str
) -> dict[str, Any]:
    """Search using Brave Search API.

    Args:
        query: Search query
        max_results: Maximum number of results
        search_type: Type of search ("web" or "news")
        api_key: Brave API key

    Returns:
        Formatted search results

    Raises:
        SearchError: If the API request fails
    """
    url = "https://api.search.brave.com/res/v1/web/search"

    headers = {
        "Accept": "application/json",
        "X-Subscription-Token": api_key,
    }

    params = {
        "q": query,
        "count": min(max_results, 20),  # Brave API max is 20 per request
    }

    if search_type == "news":
        params["freshness"] = "pd"  # Past day for news

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise SearchError(f"Brave API request failed: {e}") from e

        data = response.json()

    # Parse results
    results = []
    web_results = data.get("web", {}).get("results", [])

    for item in web_results[:max_results]:
        result = {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "snippet": item.get("description", ""),
            "published_date": item.get("age", ""),
        }
        results.append(result)

    return {
        "results": results,
        "query": query,
        "count": len(results),
    }


async def _search_duckduckgo(query: str, max_results: int) -> dict[str, Any]:
    """Search using DuckDuckGo instant answer API (fallback).

    Note: This is a simplified fallback. DDG's instant answer API is limited
    and may not return multiple results. This is primarily for basic queries.

    Args:
        query: Search query
        max_results: Maximum number of results (note: DDG API is limited)

    Returns:
        Formatted search results

    Raises:
        SearchError: If the API request fails
    """
    url = "https://api.duckduckgo.com/"
    params = {
        "q": query,
        "format": "json",
        "no_html": "1",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get(url, params=params)
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise SearchError(f"DuckDuckGo API request failed: {e}") from e

        data = response.json()

    # Parse results - DDG instant answers have different structure
    results = []

    # Abstract (main answer)
    if data.get("Abstract"):
        results.append(
            {
                "title": data.get("Heading", query),
                "url": data.get("AbstractURL", ""),
                "snippet": data.get("Abstract", ""),
                "published_date": "",
            }
        )

    # Related topics
    for topic in data.get("RelatedTopics", [])[: max_results - len(results)]:
        if isinstance(topic, dict) and "Text" in topic:
            results.append(
                {
                    "title": topic.get("Text", "").split(" - ")[0],
                    "url": topic.get("FirstURL", ""),
                    "snippet": topic.get("Text", ""),
                    "published_date": "",
                }
            )

    if not results:
        # If no results, provide a message
        results.append(
            {
                "title": "No instant answer available",
                "url": "",
                "snippet": (
                    "DuckDuckGo instant answers did not return results for this query. "
                    "Try a more specific query or ensure Brave Search API is configured."
                ),
                "published_date": "",
            }
        )

    return {
        "results": results[:max_results],
        "query": query,
        "count": len(results[:max_results]),
    }
