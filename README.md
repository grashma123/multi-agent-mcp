# Multi-Agent MCP System

A multi-agent application built using the **Model Context Protocol (MCP)**, Python, and Google's Gemini API. The system connects multiple MCP servers and allows an AI-powered orchestrator to discover tools, select appropriate tools, and execute tasks based on natural-language requests.

## Overview

This project explores how multiple specialized MCP servers can work together through a centralized AI orchestrator.

Instead of implementing every capability inside one application, the system separates functionality into independent servers. The orchestrator discovers the available tools and uses Gemini to determine which tool is appropriate for a user's request.

The application also includes a Streamlit interface for interacting with the assistant.

## Key Features

- **Multi-server MCP architecture:** Four specialized MCP servers for filesystem, database, browser, and coding operations.
- **Dynamic tool discovery:** Discovers available tools from connected MCP servers.
- **AI-powered tool selection:** Uses Google's Gemini API to select tools based on user requests.
- **Tool execution:** Routes selected operations to the appropriate MCP server.
- **Multi-step orchestration:** Supports sequential tool execution to handle requests requiring multiple operations.
- **Execution confirmation:** Includes confirmation checks for selected sensitive operations.
- **Conversation history:** Maintains local conversation and execution history.
- **Streamlit interface:** Provides a simple chat-based interface to interact with the system.

## Architecture

The application consists of five main components:

| Component | Responsibility |
|---|---|
| Filesystem MCP Server | File-related operations |
| Database MCP Server | Database operations |
| Browser MCP Server | Webpage retrieval |
| Coding MCP Server | Python code execution |
| AI Orchestrator | Tool discovery, selection and execution coordination |

### How It Works

1. The user submits a natural-language request through the Streamlit interface.
2. The orchestrator connects to the available MCP servers.
3. It discovers the tools exposed by those servers.
4. Gemini analyses the request and selects an appropriate tool.
5. The orchestrator validates the selected tool and its arguments.
6. The selected MCP server executes the operation.
7. The result is returned to the orchestrator and presented to the user.

## Technology Stack

- **Language:** Python
- **AI Model:** Google Gemini
- **Tool Integration:** Model Context Protocol (MCP)
- **MCP Framework:** FastMCP
- **Frontend:** Streamlit
- **Database:** SQLite
- **Environment Management:** Python virtual environment and environment variables

## Project Structure

```text
multi-agent-mcp/
│
├── app.py
│
├── client/
│   ├── orchestrator.py
│   ├── client.py
│   ├── database_client.py
│   ├── browser_client.py
│   └── coding_client.py
│
├── filesystem_server/
│   ├── server.py
│   ├── tools.py
│   └── requirements.txt
│
├── database_server/
│   ├── server.py
│   ├── tools.py
│   └── test.py
│
├── browser_server/
│   ├── server.py
│   ├── tools.py
│   └── requirements.txt
│
├── coding_server/
│   ├── server.py
│   └── tools.py
│
├── llm/
│   └── tool_selector.py
│
├── docs/
│   ├── ARCHITECTURE.md
│   └── SECURITY_AND_LIMITATIONS.md
│
├── .env.example
├── .gitignore
└── README.md
```

*The structure above is representative; retain the actual filenames in your repository.*

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/grashma123/multi-agent-mcp.git
cd multi-agent-mcp
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```cmd
venv\Scripts\activate
```

### 3. Install Dependencies

Install the dependencies required by the project using the provided requirements files and any root-level requirements file included in the repository.

### 4. Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a template.

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Add your own Gemini API key. Never commit your actual `.env` file.

### 5. Start the MCP Servers

Run each server in a separate terminal from the project root:

```cmd
python filesystem_server/server.py
```

```cmd
python database_server/server.py
```

```cmd
python browser_server/server.py
```

```cmd
python coding_server/server.py
```

The servers use the following local endpoints:

| Server | Endpoint |
|---|---|
| Filesystem | `http://127.0.0.1:8000/mcp` |
| Database | `http://127.0.0.1:8001/mcp` |
| Browser | `http://127.0.0.1:8002/mcp` |
| Coding | `http://127.0.0.1:8003/mcp` |

### 6. Launch the Application

Open another terminal and run:

```cmd
streamlit run app.py
```

The Streamlit application will open in your browser.

## Configuration

The application expects a Gemini API key through the `GEMINI_API_KEY` environment variable.

The MCP servers are configured to communicate through local HTTP endpoints. Ensure all required servers are running before submitting requests.

## Security Considerations and Limitations

- API credentials are stored in environment variables and excluded from version control.
- The filesystem server applies path restrictions to file operations.
- The browser server validates URLs before retrieving webpage content.
- Code execution has resource and execution-time limits, but it is **not a fully isolated security sandbox**.
- Local conversation and execution history may contain user requests and tool results.
- This project is intended for educational and portfolio demonstration purposes, not deployment as a production service.

See [Security and Limitations](docs/SECURITY_AND_LIMITATIONS.md) for further details.

## Future Improvements

- More advanced multi-agent coordination.
- Additional MCP server integrations.
- Improved tool-selection strategies.
- Enhanced user interaction and execution monitoring.

## Author

**Grashma J**

B.Tech – Computer Science and Business Systems

[GitHub](https://github.com/grashma123)

---

*Built to explore AI-powered tool orchestration and practical applications of the Model Context Protocol.*