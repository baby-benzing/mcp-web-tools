# MCP Web Tools

[![Tests](https://github.com/baby-benzing/mcp-web-tools/actions/workflows/test.yml/badge.svg)](https://github.com/baby-benzing/mcp-web-tools/actions/workflows/test.yml)

MCP server providing web search and fetch capabilities using FastMCP and Python 3.13.

## Features

- **Web Search Tool**: Search the web using Brave Search API with DuckDuckGo fallback
  - Support for web and news search types
  - Configurable result limits
  - Query validation and sanitization
  - Automatic caching with 1-hour TTL

- **Web Fetch Tool**: Retrieve and extract content from URLs
  - Support for HTML, JSON, plain text, and PDF content
  - Clean text extraction using trafilatura
  - Metadata extraction (title, description, links)
  - Safety checks (URL validation, size limits, timeouts)
  - Automatic caching with 1-hour TTL

## Installation

### Prerequisites

- Python 3.13 or higher
- [Brave Search API key](https://brave.com/search/api/) (free tier: 2000 queries/month)

### Setup

1. Clone the repository:
```bash
git clone https://github.com/baby-benzing/mcp-web-tools.git
cd mcp-web-tools
```

2. Create and activate a virtual environment:
```bash
python3.13 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install the package with development dependencies:
```bash
pip install -e ".[dev]"
```

4. Create a `.env` file from the example:
```bash
cp .env.example .env
```

5. Add your Brave Search API key to `.env`:
```bash
BRAVE_SEARCH_API_KEY=your_actual_api_key_here
```

## Usage

### Starting the Server

Run the MCP server using FastMCP:

```bash
python -m src.mcp_web_tools.server
```

Or using the FastMCP command:

```bash
fastmcp run src.mcp_web_tools.server:mcp
```

### MCP Client Configuration

Add to your MCP client configuration (e.g., Claude Desktop):

```json
{
  "mcpServers": {
    "web-tools": {
      "command": "python",
      "args": ["-m", "src.mcp_web_tools.server"],
      "cwd": "/path/to/mcp-web-tools",
      "env": {
        "BRAVE_SEARCH_API_KEY": "your_api_key_here",
        "CACHE_ENABLED": "true",
        "MAX_FETCH_SIZE_MB": "10",
        "FETCH_TIMEOUT_SECONDS": "30"
      }
    }
  }
}
```

### Tool Examples

#### Web Search

```python
# Search the web
result = await search_web(
    query="Python web scraping",
    max_results=10,
    search_type="web"
)

# Search news
news_result = await search_web(
    query="AI latest developments",
    max_results=5,
    search_type="news"
)
```

Response format:
```json
{
  "results": [
    {
      "title": "Page Title",
      "url": "https://example.com",
      "snippet": "Description of the page...",
      "published_date": "2024-01-01"
    }
  ],
  "query": "Python web scraping",
  "count": 10
}
```

#### Web Fetch

```python
# Fetch and extract clean text from HTML
result = await fetch_web(
    url="https://example.com/article",
    extract_text=True,
    include_metadata=True
)

# Fetch JSON data
json_result = await fetch_web(
    url="https://api.example.com/data",
    extract_text=False,
    include_metadata=False
)
```

Response format:
```json
{
  "content_text": "Extracted clean text...",
  "content_type": "text/html",
  "status_code": 200,
  "url": "https://example.com/article",
  "title": "Article Title",
  "meta_description": "Article description",
  "links": [
    {
      "href": "https://example.com/link",
      "text": "Link text"
    }
  ]
}
```

## Configuration

Environment variables (see `.env.example`):

| Variable | Description | Default |
|----------|-------------|---------|
| `BRAVE_SEARCH_API_KEY` | Brave Search API key (required for search) | - |
| `CACHE_ENABLED` | Enable/disable caching | `true` |
| `MAX_FETCH_SIZE_MB` | Maximum content size in MB | `10` |
| `FETCH_TIMEOUT_SECONDS` | Fetch timeout in seconds | `30` |

## Rate Limits

- **Brave Search API**: Free tier provides 2000 queries/month
- **DuckDuckGo Fallback**: Limited to instant answers, may not return full search results
- **Caching**: 1-hour TTL helps reduce API calls for repeated queries

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src/mcp_web_tools --cov-report=term-missing

# Run specific test file
pytest tests/test_search.py
```

### Code Formatting

```bash
# Format code with black
black src tests

# Lint with ruff
ruff check src tests
```

### Project Structure

```
mcp-web-tools/
├── src/
│   └── mcp_web_tools/
│       ├── __init__.py
│       ├── server.py          # MCP server definition
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── search.py      # Web search implementation
│       │   └── fetch.py       # Web fetch implementation
│       └── utils/
│           ├── __init__.py
│           ├── cache.py       # Caching utilities
│           └── validators.py  # URL and query validation
├── tests/
│   ├── __init__.py
│   ├── test_search.py         # Search tool tests
│   ├── test_fetch.py          # Fetch tool tests
│   └── test_integration.py    # Integration tests
├── pyproject.toml             # Project configuration
├── .env.example               # Environment variables template
└── README.md
```

## Security Considerations

- Local and private IP addresses are blocked
- File URLs are not allowed
- Content size limits prevent memory issues
- Timeouts prevent hanging requests
- Input validation on all parameters

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and linting
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Acknowledgments

- Built with [FastMCP](https://github.com/jlowin/fastmcp)
- Text extraction powered by [trafilatura](https://github.com/adbar/trafilatura)
- Search powered by [Brave Search API](https://brave.com/search/api/)