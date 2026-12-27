# System Architecture

## 1. Overview

The Multi-Agent MCP System follows a modular client-server architecture based on the Model Context Protocol (MCP).

It consists of:
- A Streamlit-based user interface.
- A central AI orchestrator.
- A Gemini-powered tool selection component.
- Four independent MCP servers.

Each server exposes specialized tools through MCP, allowing the orchestrator to discover and invoke capabilities dynamically.

## 2. High-Level Architecture

```mermaid
flowchart TD
    U[User] --> UI[Streamlit Interface]
    UI --> O[AI Orchestrator]

    O <--> G[Gemini API]

    O <--> F[Filesystem MCP Server]
    O <--> D[Database MCP Server]
    O <--> B[Browser MCP Server]
    O <--> C[Coding MCP Server]

    F --> R[Tool Execution Result]
    D --> R
    B --> R
    C --> R

    R --> O
    O --> UI
```

## 3. Core Components

### 3.1 Streamlit Interface

The frontend provides a chat-based interface through which users submit natural-language requests and view execution results.

Responsibilities:
- Accept user input.
- Display assistant responses.
- Show tool execution activity.
- Maintain the current chat session.

### 3.2 AI Orchestrator

The orchestrator is the central coordination component.

Responsibilities:
- Establish connections with MCP servers.
- Discover tools exposed by connected servers.
- Coordinate tool selection and execution.
- Validate tool arguments.
- Handle execution results and errors.
- Maintain conversation and execution history.

### 3.3 Gemini Tool Selector

The Gemini integration analyses the user's request and the available tool descriptions.

It helps determine:
- Which server contains the appropriate tool.
- Which tool should be invoked.
- What arguments should be passed.

The orchestrator remains responsible for validating and executing the selected operation.

### 3.4 MCP Servers

Each server provides a separate capability.

| Server | Responsibility |
|---|---|
| Filesystem | File operations |
| Database | SQLite database operations |
| Browser | Webpage retrieval |
| Coding | Python code execution |

The servers communicate with the orchestrator using MCP over Streamable HTTP.

## 4. Communication Flow

A typical request follows this sequence:

1. The user submits a request through Streamlit.
2. The orchestrator establishes MCP connections.
3. Available tools are discovered from the connected servers.
4. Tool information is provided to the Gemini tool selector.
5. Gemini selects an appropriate tool and generates its arguments.
6. The orchestrator validates the selection and arguments.
7. The selected server receives and executes the tool call.
8. The result is returned to the orchestrator.
9. The assistant presents the result through Streamlit.

## 5. Server Configuration

The four MCP servers run independently on localhost.

| Server | Port | MCP Endpoint |
|---|---:|---|
| Filesystem | 8000 | `/mcp` |
| Database | 8001 | `/mcp` |
| Browser | 8002 | `/mcp` |
| Coding | 8003 | `/mcp` |

## 6. Design Principles

- **Modularity:** Each server has a distinct responsibility.
- **Separation of concerns:** Tool implementation is separated from orchestration and presentation.
- **Dynamic discovery:** The orchestrator discovers tools rather than relying entirely on a fixed tool list.
- **Extensibility:** Additional MCP servers can be integrated into the architecture.
- **Centralized coordination:** Tool selection and execution are coordinated through the orchestrator.

## 7. Limitations

This is an educational and portfolio project. It is designed to demonstrate MCP integration and AI-powered tool orchestration rather than provide a production-grade distributed system.

See [Security and Limitations](SECURITY_AND_LIMITATIONS.md) for further information.