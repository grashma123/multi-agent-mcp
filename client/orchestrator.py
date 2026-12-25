import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def filesystem_operation():
    async with streamablehttp_client(
        "http://127.0.0.1:8000/mcp"
    ) as (read_stream, write_stream, _):

        async with ClientSession(read_stream, write_stream) as session:

            await session.initialize()

            result = await session.call_tool(
                "get_files",
                {"path": "."}
            )

            print(result)


async def database_operation():
    async with streamablehttp_client(
        "http://127.0.0.1:8001/mcp"
    ) as (read_stream, write_stream, _):

        async with ClientSession(read_stream, write_stream) as session:

            await session.initialize()

            result = await session.call_tool(
                "get_students",
                {}
            )

            print(result)


async def browser_operation():
    async with streamablehttp_client(
        "http://127.0.0.1:8002/mcp"
    ) as (read_stream, write_stream, _):

        async with ClientSession(read_stream, write_stream) as session:

            await session.initialize()

            choice = input(
                "\n1. Fetch Webpage\n"
                "2. Search Web\n"
                "Enter choice: "
            )

            if choice == "1":

                url = input("Enter URL: ")

                result = await session.call_tool(
                    "get_webpage",
                    {"url": url}
                )

                print(result)

            elif choice == "2":

                query = input("Enter search query: ")

                result = await session.call_tool(
                    "web_search",
                    {"query": query}
                )

                print(result)

            else:
                print("Invalid choice")


async def coding_operation():
    async with streamablehttp_client(
        "http://127.0.0.1:8003/mcp"
    ) as (read_stream, write_stream, _):

        async with ClientSession(read_stream, write_stream) as session:

            await session.initialize()

            print("\n===== PYTHON CODE EXECUTION =====")

            print("Enter your Python code.")
            print("Type END on a new line to finish.")

            lines = []

            while True:
                line = input()

                if line.strip() == "END":
                    break

                lines.append(line)

            code = "\n".join(lines)

            result = await session.call_tool(
                "run_python",
                {"code": code}
            )

            print("\nExecution Result:")
            print(result)


async def main():

    while True:

        choice = input(
            "\n===== MULTI-AGENT MCP SYSTEM =====\n"
            "1. List Files\n"
            "2. Show Students\n"
            "3. Browser Operations\n"
            "4. Python Code Execution\n"
            "5. Exit\n"
            "Enter choice: "
        )

        if choice == "1":
            await filesystem_operation()

        elif choice == "2":
            await database_operation()

        elif choice == "3":
            await browser_operation()

        elif choice == "4":
            await coding_operation()

        elif choice == "5":
            print("Goodbye")
            break

        else:
            print("Invalid choice")


asyncio.run(main())

