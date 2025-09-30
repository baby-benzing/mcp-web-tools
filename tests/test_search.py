"""Tests for the web search tool."""

import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.mcp_web_tools.tools.search import SearchError, web_search


@pytest.mark.asyncio
async def test_search_valid_query():
    """Test successful search with valid query."""
    mock_response_data = {
        "web": {
            "results": [
                {
                    "title": "Test Result",
                    "url": "https://example.com",
                    "description": "Test description",
                    "age": "2024-01-01",
                }
            ]
        }
    }

    with patch("src.mcp_web_tools.tools.search.httpx.AsyncClient") as mock_client:
        mock_get = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        mock_client.return_value.__aenter__.return_value.get = mock_get

        # Set env var for API key
        os.environ["BRAVE_SEARCH_API_KEY"] = "test_key"

        result = await web_search("test query", use_cache=False)

        assert result["count"] == 1
        assert result["query"] == "test query"
        assert len(result["results"]) == 1
        assert result["results"][0]["title"] == "Test Result"
        assert result["results"][0]["url"] == "https://example.com"


@pytest.mark.asyncio
async def test_search_empty_query():
    """Test search with empty query."""
    with pytest.raises(SearchError) as exc_info:
        await web_search("", use_cache=False)

    assert "Invalid query" in str(exc_info.value)


@pytest.mark.asyncio
async def test_search_query_too_long():
    """Test search with query exceeding max length."""
    long_query = "a" * 401

    with pytest.raises(SearchError) as exc_info:
        await web_search(long_query, use_cache=False)

    assert "exceeds maximum length" in str(exc_info.value)


@pytest.mark.asyncio
async def test_search_invalid_search_type():
    """Test search with invalid search type."""
    with pytest.raises(SearchError) as exc_info:
        await web_search("test", search_type="invalid", use_cache=False)

    assert "Invalid search_type" in str(exc_info.value)


@pytest.mark.asyncio
async def test_search_invalid_max_results():
    """Test search with invalid max_results."""
    with pytest.raises(SearchError) as exc_info:
        await web_search("test", max_results=0, use_cache=False)

    assert "max_results must be an integer" in str(exc_info.value)


@pytest.mark.asyncio
async def test_search_max_results_parameter():
    """Test search respects max_results parameter."""
    mock_response_data = {
        "web": {
            "results": [
                {"title": f"Result {i}", "url": f"https://example.com/{i}", "description": "Desc"}
                for i in range(20)
            ]
        }
    }

    with patch("src.mcp_web_tools.tools.search.httpx.AsyncClient") as mock_client:
        mock_get = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        mock_client.return_value.__aenter__.return_value.get = mock_get

        os.environ["BRAVE_SEARCH_API_KEY"] = "test_key"

        result = await web_search("test", max_results=5, use_cache=False)

        assert result["count"] == 5
        assert len(result["results"]) == 5


@pytest.mark.asyncio
async def test_search_api_error():
    """Test handling of API errors."""
    with patch("src.mcp_web_tools.tools.search.httpx.AsyncClient") as mock_client:
        mock_get = AsyncMock()
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = Exception("API Error")
        mock_get.return_value = mock_response

        mock_client.return_value.__aenter__.return_value.get = mock_get

        os.environ["BRAVE_SEARCH_API_KEY"] = "test_key"

        # Should fall back to DuckDuckGo and handle gracefully
        with pytest.raises(SearchError):
            await web_search("test", use_cache=False)


@pytest.mark.asyncio
async def test_search_sanitizes_query():
    """Test that query is sanitized (multiple spaces removed)."""
    mock_response_data = {"web": {"results": []}}

    with patch("src.mcp_web_tools.tools.search.httpx.AsyncClient") as mock_client:
        mock_get = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        mock_client.return_value.__aenter__.return_value.get = mock_get

        os.environ["BRAVE_SEARCH_API_KEY"] = "test_key"

        result = await web_search("test    query   with   spaces", use_cache=False)

        # Query should be sanitized in the result
        assert result["query"] == "test query with spaces"


@pytest.mark.asyncio
async def test_search_cache_usage():
    """Test that caching works correctly."""
    mock_response_data = {
        "web": {"results": [{"title": "Test", "url": "https://test.com", "description": ""}]}
    }

    with patch("src.mcp_web_tools.tools.search.httpx.AsyncClient") as mock_client:
        mock_get = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        mock_client.return_value.__aenter__.return_value.get = mock_get

        os.environ["BRAVE_SEARCH_API_KEY"] = "test_key"

        # First call - should hit API
        result1 = await web_search("test", use_cache=True)

        # Second call - should use cache
        result2 = await web_search("test", use_cache=True)

        # Should only call API once
        assert mock_get.call_count == 1

        # Results should be identical
        assert result1 == result2


@pytest.mark.asyncio
async def test_search_news_type():
    """Test search with news type."""
    mock_response_data = {"web": {"results": []}}

    with patch("src.mcp_web_tools.tools.search.httpx.AsyncClient") as mock_client:
        mock_get = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        mock_client.return_value.__aenter__.return_value.get = mock_get

        os.environ["BRAVE_SEARCH_API_KEY"] = "test_key"

        await web_search("test", search_type="news", use_cache=False)

        # Verify the call was made with correct parameters
        call_args = mock_get.call_args
        assert call_args.kwargs["params"]["freshness"] == "pd"
