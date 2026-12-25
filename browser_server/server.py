
from mcp.server.fastmcp import FastMCP
from tools import fetch_page, search_web

mcp = FastMCP("Browser Server")


@mcp.tool()
def get_webpage(url: str):
    """Fetch content from a webpage."""
    return fetch_page(url)


@mcp.tool()
def web_search(query: str):
    """Search the web and return relevant results."""
    return search_web(query)


if __name__ == "__main__":
    print("Browser MCP Server Running...")
    mcp.settings.port = 8002
    mcp.run(transport="streamable-http")
