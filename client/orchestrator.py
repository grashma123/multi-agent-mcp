
import asyncio
import json
import os
import sys

from datetime import datetime
from pathlib import Path

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from llm.tool_selector import (
    plan_next_action,
    generate_final_response
)


SERVERS = {
    "filesystem": "http://127.0.0.1:8000/mcp",
    "database": "http://127.0.0.1:8001/mcp",
    "browser": "http://127.0.0.1:8002/mcp",
    "coding": "http://127.0.0.1:8003/mcp"
}


DISCOVERY_TIMEOUT = 8
EXECUTION_TIMEOUT = 20
MAX_DISCOVERY_ATTEMPTS = 2

MAX_AGENT_STEPS = 8
MAX_HISTORY_TURNS = 10
MAX_TOOL_RESULT_CHARS = 8000
MAX_HISTORY_RECORDS = 100


MEMORY_FILE = (
    PROJECT_ROOT / "client" / "conversation_memory.json"
)

EXECUTION_FILE = (
    PROJECT_ROOT / "client" / "execution_history.json"
)


# ==========================================
# GENERAL UTILITIES
# ==========================================

def current_timestamp():

    return datetime.now().astimezone().isoformat(
        timespec="seconds"
    )


def truncate_text(value, limit=MAX_TOOL_RESULT_CHARS):

    value = str(value)

    if len(value) > limit:
        return value[:limit] + "\n...[TRUNCATED]"

    return value


def emit(message, event_callback=None):

    print(message)

    if event_callback:
        event_callback(str(message))


def load_json_file(file_path, default):

    try:

        if not file_path.exists():
            return default

        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)

    except (json.JSONDecodeError, OSError) as error:

        print(
            f"[WARNING] Could not load "
            f"{file_path.name}: {error}"
        )

        return default


def save_json_file(file_path, data):

    try:

        file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temporary_path = file_path.with_suffix(".tmp")

        with open(temporary_path, "w", encoding="utf-8") as file:

            json.dump(
                data,
                file,
                indent=2,
                ensure_ascii=False
            )

        os.replace(temporary_path, file_path)

    except OSError as error:

        print(
            f"[WARNING] Could not save "
            f"{file_path.name}: {error}"
        )


# ==========================================
# MEMORY MANAGEMENT
# ==========================================

def load_conversation_memory():

    data = load_json_file(
        MEMORY_FILE,
        {"conversations": []}
    )

    if not isinstance(data, dict):
        return {"conversations": []}

    if not isinstance(data.get("conversations"), list):
        data["conversations"] = []

    return data


def load_execution_history():

    data = load_json_file(
        EXECUTION_FILE,
        {"executions": []}
    )

    if not isinstance(data, dict):
        return {"executions": []}

    if not isinstance(data.get("executions"), list):
        data["executions"] = []

    return data


def save_conversation(user_request, assistant_response):

    memory = load_conversation_memory()

    memory["conversations"].append({
        "timestamp": current_timestamp(),
        "user": user_request,
        "assistant": assistant_response
    })

    memory["conversations"] = (
        memory["conversations"][-MAX_HISTORY_TURNS:]
    )

    save_json_file(MEMORY_FILE, memory)


def save_execution(user_request, steps, status):

    history = load_execution_history()

    history["executions"].append({
        "timestamp": current_timestamp(),
        "user_request": user_request,
        "status": status,
        "steps": steps
    })

    history["executions"] = (
        history["executions"][-MAX_HISTORY_RECORDS:]
    )

    save_json_file(EXECUTION_FILE, history)


def get_recent_conversations():

    memory = load_conversation_memory()

    return memory["conversations"][-MAX_HISTORY_TURNS:]


# ==========================================
# MCP RESULT SERIALIZATION
# ==========================================

def serialize_mcp_result(result):

    parts = []

    structured = getattr(
        result,
        "structuredContent",
        None
    )

    if structured is not None:

        try:

            parts.append(
                json.dumps(
                    structured,
                    ensure_ascii=False,
                    indent=2
                )
            )

        except TypeError:

            parts.append(str(structured))

    content_blocks = getattr(
        result,
        "content",
        []
    ) or []

    for block in content_blocks:

        block_text = getattr(
            block,
            "text",
            None
        )

        if block_text is not None:
            parts.append(block_text)
        else:
            parts.append(str(block))

    if not parts:
        return str(result)

    return truncate_text("\n".join(parts))


# ==========================================
# JSON SCHEMA VALIDATION
# ==========================================

def validate_schema(value, schema, field_name="arguments"):

    if not isinstance(schema, dict):
        return True, None

    expected_type = schema.get("type")

    type_checks = {
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "string": lambda v: isinstance(v, str),
        "integer": lambda v: isinstance(v, int)
        and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float))
        and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
        "null": lambda v: v is None
    }

    if expected_type in type_checks:

        if not type_checks[expected_type](value):

            return False, (
                f"{field_name} must be of type {expected_type}."
            )

    if "enum" in schema and value not in schema["enum"]:

        return False, (
            f"{field_name} must be one of {schema['enum']}."
        )

    if expected_type == "object":

        required = schema.get("required", [])
        properties = schema.get("properties", {})

        for required_field in required:

            if required_field not in value:

                return False, (
                    f"Missing required argument: {required_field}"
                )

        if schema.get("additionalProperties") is False:

            for key in value:

                if key not in properties:
                    return False, f"Unexpected argument: {key}"

        for key, item in value.items():

            if key in properties:

                valid, error = validate_schema(
                    item,
                    properties[key],
                    key
                )

                if not valid:
                    return False, error

    if expected_type == "array":

        item_schema = schema.get("items")

        if item_schema:

            for index, item in enumerate(value):

                valid, error = validate_schema(
                    item,
                    item_schema,
                    f"{field_name}[{index}]"
                )

                if not valid:
                    return False, error

    return True, None


# ==========================================
# MCP TOOL DISCOVERY
# ==========================================

async def discover_server_tools(server_name, server_url):

    try:

        async with streamablehttp_client(server_url) as (
            read_stream,
            write_stream,
            _
        ):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                response = await session.list_tools()

                tools = []

                for tool in response.tools:

                    tools.append({
                        "server": server_name,
                        "server_url": server_url,
                        "name": tool.name,
                        "description": tool.description or "",
                        "input_schema": (
                            getattr(tool, "inputSchema", None)
                            or {}
                        )
                    })

                return tools

    except Exception as error:

        raise RuntimeError(
            f"{server_name} discovery failed: {error}"
        )


async def discover_tools(event_callback=None):

    all_tools = []

    emit(
        "\n===== MCP TOOL DISCOVERY =====",
        event_callback
    )

    server_status = {}

    for server_name, server_url in SERVERS.items():

        discovered = False

        for attempt in range(MAX_DISCOVERY_ATTEMPTS):

            try:

                tools = await asyncio.wait_for(
                    discover_server_tools(
                        server_name,
                        server_url
                    ),
                    timeout=DISCOVERY_TIMEOUT
                )

                all_tools.extend(tools)

                server_status[server_name] = {
                    "status": "connected",
                    "tools": len(tools)
                }

                emit(
                    f"[CONNECTED] {server_name}: "
                    f"{len(tools)} tools",
                    event_callback
                )

                discovered = True
                break

            except Exception as error:

                emit(
                    f"[WARNING] {server_name}: "
                    f"attempt {attempt + 1} failed: {error}",
                    event_callback
                )

                if attempt < MAX_DISCOVERY_ATTEMPTS - 1:
                    await asyncio.sleep(1)

        if not discovered:

            server_status[server_name] = {
                "status": "unavailable",
                "tools": 0
            }

            emit(
                f"[UNAVAILABLE] {server_name}",
                event_callback
            )

    emit(
        f"\nTotal discovered tools: {len(all_tools)}",
        event_callback
    )

    return all_tools, server_status


# ==========================================
# CONFIRMATION POLICY
# ==========================================

def requires_confirmation(server_name, tool_name):

    tool_name = tool_name.lower()

    sensitive_tools = {
        ("database", "add_student"),
        ("database", "create_students_table"),
        ("coding", "run_python")
    }

    if (server_name, tool_name) in sensitive_tools:
        return True

    sensitive_words = [
        "delete",
        "remove",
        "drop",
        "update",
        "write",
        "send",
        "execute",
        "run",
        "create",
        "add"
    ]

    return any(
        word in tool_name
        for word in sensitive_words
    )


def confirm_execution(
    server_name,
    tool_name,
    confirmation_callback=None
):

    print("\n===== CONFIRMATION REQUIRED =====")
    print(f"Server: {server_name}")
    print(f"Tool: {tool_name}")

    if server_name == "coding" and tool_name == "run_python":

        print(
            "\nWARNING: Python code execution is NOT "
            "a secure sandbox."
        )

        print(
            "Only execute code you trust."
        )

    if confirmation_callback:

        return confirmation_callback(
            server_name,
            tool_name
        ) is True

    answer = input(
        "\nContinue? (yes/no): "
    ).strip().lower()

    return answer in ["yes", "y"]


# ==========================================
# MCP TOOL EXECUTION
# ==========================================

async def call_server_tool(
    server_name,
    tool_name,
    arguments
):

    server_url = SERVERS.get(server_name)

    if not server_url:
        raise ValueError("Unknown MCP server.")

    async with streamablehttp_client(server_url) as (
        read_stream,
        write_stream,
        _
    ):

        async with ClientSession(
            read_stream,
            write_stream
        ) as session:

            await session.initialize()

            result = await session.call_tool(
                tool_name,
                arguments=arguments
            )

            return result


async def execute_selected_tool(
    server_name,
    tool_name,
    arguments,
    available_tools,
    confirmation_callback=None
):

    selected_tool = next(
        (
            tool for tool in available_tools
            if tool["server"] == server_name
            and tool["name"] == tool_name
        ),
        None
    )

    if selected_tool is None:

        return {
            "status": "error",
            "result": "Selected tool is not available."
        }

    if not isinstance(arguments, dict):

        return {
            "status": "error",
            "result": "Tool arguments must be a dictionary."
        }

    schema = selected_tool.get(
        "input_schema",
        {}
    )

    valid, error = validate_schema(
        arguments,
        schema
    )

    if not valid:

        return {
            "status": "error",
            "result": error
        }

    if requires_confirmation(server_name, tool_name):

        if not confirm_execution(
            server_name,
            tool_name,
            confirmation_callback
        ):

            return {
                "status": "cancelled",
                "result": "User declined execution."
            }

    try:

        result = await asyncio.wait_for(
            call_server_tool(
                server_name,
                tool_name,
                arguments
            ),
            timeout=EXECUTION_TIMEOUT
        )

        output = serialize_mcp_result(result)

        if getattr(result, "isError", False):

            return {
                "status": "error",
                "result": output
            }

        return {
            "status": "success",
            "result": output
        }

    except asyncio.TimeoutError:

        return {
            "status": "error",
            "result": (
                f"Tool execution timed out after "
                f"{EXECUTION_TIMEOUT} seconds."
            )
        }

    except Exception as error:

        return {
            "status": "error",
            "result": str(error)
        }


# ==========================================
# REUSABLE AGENT INTERFACE
# ==========================================

async def run_agent(
    user_request,
    event_callback=None,
    confirmation_callback=None
):

    user_request = user_request.strip()

    if not user_request:

        return {
            "status": "error",
            "response": "Request cannot be empty.",
            "steps": [],
            "servers": {}
        }

    def log(message):

        emit(message, event_callback)

    log("===== MCP TOOL DISCOVERY =====")

    available_tools, server_status = await discover_tools(
        event_callback
    )

    if not available_tools:

        return {
            "status": "error",
            "response": "No MCP servers are available.",
            "steps": [],
            "servers": server_status
        }

    conversation_history = get_recent_conversations()

    # Current request only.
    execution_history = []

    task_status = "completed"

    log("===== MULTI-STEP EXECUTION =====")

    for step_number in range(1, MAX_AGENT_STEPS + 1):

        log(
            f"----- PLANNING STEP {step_number} -----"
        )

        try:

            action = plan_next_action(
                user_request,
                [
                    {
                        "server": tool["server"],
                        "name": tool["name"],
                        "description": tool["description"],
                        "input_schema": tool["input_schema"]
                    }
                    for tool in available_tools
                ],
                conversation_history,
                execution_history
            )

        except Exception as error:

            log(f"[ERROR] Gemini planning failed: {error}")

            task_status = "planning_failed"
            break

        if action["action"] == "finish":

            task_status = (
                "completed"
                if action.get("completed") is True
                else "incomplete"
            )

            log("[AGENT] Gemini finished planning.")
            log(f"Task status: {task_status}")
            log(f"Reason: {action.get('reason', '')}")

            break

        server_name = action["server"]
        tool_name = action["tool_name"]
        arguments = action["arguments"]

        log(f"Selected server: {server_name}")
        log(f"Selected tool: {tool_name}")

        log(
            f"Arguments: "
            f"{json.dumps(arguments, ensure_ascii=False)}"
        )

        log("Executing MCP tool...")

        execution_result = await execute_selected_tool(
            server_name,
            tool_name,
            arguments,
            available_tools,
            confirmation_callback
        )

        step_record = {
            "step": step_number,
            "server": server_name,
            "tool": tool_name,
            "tool_name": tool_name,
            "arguments": arguments,
            "status": execution_result["status"],
            "result": truncate_text(
                execution_result["result"]
            )
        }

        execution_history.append(step_record)

        log(
            f"[STEP STATUS] "
            f"{execution_result['status'].upper()}"
        )

        log(execution_result["result"])

        if execution_result["status"] == "cancelled":

            task_status = "cancelled"
            break

    else:

        task_status = "step_limit_reached"

        log(
            f"[WARNING] Maximum limit of "
            f"{MAX_AGENT_STEPS} steps reached."
        )

    # ======================================
    # FINAL RESPONSE
    # ======================================

    log("===== GENERATING FINAL RESPONSE =====")

    try:

        final_response = generate_final_response(
            user_request,
            conversation_history,
            execution_history,
            task_status
        )

    except Exception as error:

        log(
            f"[WARNING] Final response failed: {error}"
        )

        final_response = "\n\n".join(
            [
                (
                    f"Step {step['step']}: "
                    f"{step['server']}.{step['tool']}\n"
                    f"Status: {step['status']}\n"
                    f"Result: {step['result']}"
                )
                for step in execution_history
            ]
        )

        if not final_response:
            final_response = f"Overall status: {task_status}"

    # ======================================
    # SAVE HISTORY AND MEMORY
    # ======================================

    save_execution(
        user_request,
        execution_history,
        task_status
    )

    save_conversation(
        user_request,
        final_response
    )

    return {
        "status": task_status,
        "response": final_response,
        "steps": execution_history,
        "servers": server_status
    }


# ==========================================
# TERMINAL INTERFACE
# ==========================================

async def intelligent_operation():

    print("\n===== INTELLIGENT MCP ASSISTANT =====")

    user_request = input(
        "\nWhat would you like me to do? "
    ).strip()

    if not user_request:
        print("[ERROR] Request cannot be empty.")
        return

    result = await run_agent(user_request)

    print("\n===== RESULT =====")
    print(result["response"])

    print("\n[MEMORY] Conversation saved.")
    print("[HISTORY] Execution history saved.")


# ==========================================
# MANUAL OPERATIONS
# ==========================================

async def manual_operation(
    server_name,
    tool_name,
    arguments
):

    available_tools = await discover_server_tools(
        server_name,
        SERVERS[server_name]
    )

    result = await execute_selected_tool(
        server_name,
        tool_name,
        arguments,
        available_tools
    )

    print("\n===== RESULT =====")
    print(result["result"])


async def filesystem_operation():

    path = input(
        "Enter directory path (default .): "
    ).strip() or "."

    await manual_operation(
        "filesystem",
        "get_files",
        {"path": path}
    )


async def database_operation():

    await manual_operation(
        "database",
        "get_students",
        {}
    )


async def browser_operation():

    print("\n1. Get webpage")
    print("2. Web search")

    choice = input("Choose: ").strip()

    if choice == "1":

        url = input("Enter URL: ").strip()

        await manual_operation(
            "browser",
            "get_webpage",
            {"url": url}
        )

    elif choice == "2":

        query = input("Enter search query: ").strip()

        await manual_operation(
            "browser",
            "web_search",
            {"query": query}
        )

    else:

        print("[ERROR] Invalid browser option.")


async def coding_operation():

    print("\nEnter Python code.")
    print("Type END on a new line to finish.\n")

    lines = []

    while True:

        line = input()

        if line.strip() == "END":
            break

        lines.append(line)

    code = "\n".join(lines)

    if not code.strip():

        print("[ERROR] No code entered.")
        return

    await manual_operation(
        "coding",
        "run_python",
        {"code": code}
    )


# ==========================================
# EXECUTION HISTORY VIEWER
# ==========================================

def display_execution_history():

    history = load_execution_history()

    executions = history["executions"]

    print("\n===== EXECUTION HISTORY =====")

    if not executions:

        print("No previous executions found.")
        return

    for execution in reversed(executions[-10:]):

        print("\n--------------------------------")

        print(f"Time: {execution['timestamp']}")
        print(f"Request: {execution['user_request']}")
        print(f"Status: {execution['status']}")

        for step in execution["steps"]:

            print(
                f"\nStep {step['step']}: "
                f"{step['server']}.{step['tool']}"
            )

            print(f"Status: {step['status']}")

            print(
                f"Result: {step['result'][:500]}"
            )


# ==========================================
# MAIN MENU
# ==========================================

async def main():

    while True:

        print("\n====================================")
        print("       MULTI-AGENT MCP SYSTEM")
        print("====================================")

        print("1. Filesystem Server")
        print("2. Database Server")
        print("3. Browser Server")
        print("4. Coding Server")
        print("5. Intelligent Multi-Agent Assistant")
        print("6. View Execution History")
        print("7. Exit")

        choice = input(
            "\nEnter your choice: "
        ).strip()

        try:

            if choice == "1":

                await filesystem_operation()

            elif choice == "2":

                await database_operation()

            elif choice == "3":

                await browser_operation()

            elif choice == "4":

                await coding_operation()

            elif choice == "5":

                await intelligent_operation()

            elif choice == "6":

                display_execution_history()

            elif choice == "7":

                print("\nExiting MCP system...")
                break

            else:

                print("[ERROR] Invalid menu choice.")

        except KeyboardInterrupt:

            print("\nOperation interrupted by user.")

        except Exception as error:

            print(f"\n[ERROR] {error}")


if __name__ == "__main__":

    try:

        asyncio.run(main())

    except KeyboardInterrupt:

        print("\nMCP system stopped.")

