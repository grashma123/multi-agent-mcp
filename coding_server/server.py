
from mcp.server.fastmcp import FastMCP
from tools import execute_python_code

mcp = FastMCP("Coding Server")


@mcp.tool()
def run_python(code: str):
    """Execute Python code and return its output and errors."""
    return execute_python_code(code)


if __name__ == "__main__":
    print("Coding MCP Server Running...")
    mcp.settings.port = 8003
    mcp.run(transport="streamable-http")
