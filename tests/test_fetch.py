"""Tests for the web fetch tool."""

import pytest

from src.mcp_web_tools.tools.fetch import FetchError, web_fetch


@pytest.mark.asyncio
async def test_fetch_invalid_url():
    """Test fetching with invalid URL."""
    with pytest.raises(FetchError) as exc_info:
        await web_fetch("not a url", use_cache=False)

    assert "Invalid URL" in str(exc_info.value)


@pytest.mark.asyncio
async def test_fetch_local_url_blocked():
    """Test that local URLs are blocked."""
    with pytest.raises(FetchError) as exc_info:
        await web_fetch("http://localhost/test", use_cache=False)

    assert "Local/private IP addresses are not allowed" in str(exc_info.value)


@pytest.mark.asyncio
async def test_fetch_private_ip_blocked():
    """Test that private IP addresses are blocked."""
    with pytest.raises(FetchError) as exc_info:
        await web_fetch("http://192.168.1.1/test", use_cache=False)

    assert "Local/private IP addresses are not allowed" in str(exc_info.value)


@pytest.mark.asyncio
async def test_fetch_file_url_blocked():
    """Test that file:// URLs are blocked."""
    with pytest.raises(FetchError) as exc_info:
        await web_fetch("file:///etc/passwd", use_cache=False)

    assert "URL must use http or https scheme" in str(exc_info.value)