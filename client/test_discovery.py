
import asyncio
from orchestrator import discover_tools


async def main():

    print("===== AUTOMATIC MCP TOOL DISCOVERY =====")

    tools = await discover_tools()

    for tool in tools:

        print("\nServer:", tool["server"])
        print("Tool:", tool["name"])
        print("Description:", tool["description"])
        print("Input Schema:", tool["input_schema"])


asyncio.run(main())
