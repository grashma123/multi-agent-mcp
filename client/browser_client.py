
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():

    async with streamablehttp_client(
        "http://127.0.0.1:8002/mcp"
    ) as (read_stream, write_stream, _):

        async with ClientSession(read_stream, write_stream) as session:

            await session.initialize()

            # Discover available MCP tools
            tools = await session.list_tools()

            print("\nAvailable Tools:")

            for tool in tools.tools:
                print("-", tool.name)

            # Test webpage fetching
            print("\n--- WEBPAGE FETCH TEST ---")

            webpage = await session.call_tool(
                "get_webpage",
                {"url": "https://example.com"}
            )

            print(webpage)

            # Test web search
            print("\n--- WEB SEARCH TEST ---")

            search = await session.call_tool(
                "web_search",
                {"query": "Model Context Protocol"}
            )

            print(search)


asyncio.run(main())
