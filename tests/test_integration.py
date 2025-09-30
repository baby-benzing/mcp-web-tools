"""Integration tests for the MCP server."""

import pytest

from src.mcp_web_tools.server import mcp, fetch_web, search_web


def test_mcp_server_initialization():
    """Test that MCP server initializes correctly."""
    assert mcp is not None
    assert mcp.name == "mcp-web-tools"


@pytest.mark.asyncio
async def test_search_tool_exists():
    """Test that search_web tool is callable."""
    assert search_web is not None
    assert hasattr(search_web, "fn")
    assert callable(search_web.fn)

    # Test error handling with invalid query
    result = await search_web.fn(query="", max_results=10, search_type="web")
    assert "error" in result
    assert result["count"] == 0


@pytest.mark.asyncio
async def test_fetch_tool_exists():
    """Test that fetch_web tool is callable."""
    assert fetch_web is not None
    assert hasattr(fetch_web, "fn")
    assert callable(fetch_web.fn)

    # Test error handling with invalid URL
    result = await fetch_web.fn(url="not a url", extract_text=True, include_metadata=True)
    assert "error" in result
    assert result["content_text"] == ""