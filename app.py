
import asyncio
import streamlit as st

from client.orchestrator import run_agent, SERVERS


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Multi-Agent MCP Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# SESSION STATE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "server_status" not in st.session_state:
    st.session_state.server_status = {}

if "total_requests" not in st.session_state:
    st.session_state.total_requests = 0


# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1250px;
}

.main-title {
    font-size: 2.3rem;
    font-weight: 700;
    margin-bottom: 0.3rem;
}

.subtitle {
    color: #9CA3AF;
    font-size: 1rem;
    margin-bottom: 1.5rem;
}

.server-card {
    background-color: rgba(128, 128, 128, 0.08);
    padding: 15px;
    border-radius: 12px;
    border: 1px solid rgba(128, 128, 128, 0.2);
    margin-bottom: 8px;
}

.server-name {
    font-weight: 600;
    font-size: 15px;
}

.server-url {
    color: #9CA3AF;
    font-size: 11px;
    overflow-wrap: anywhere;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# SERVER CONFIGURATION
# ==========================================

SERVER_DETAILS = {
    "filesystem": {
        "icon": "📁",
        "description": "File and directory management"
    },
    "database": {
        "icon": "🗄️",
        "description": "Database operations"
    },
    "browser": {
        "icon": "🌐",
        "description": "Web browsing and search"
    },
    "coding": {
        "icon": "💻",
        "description": "Python code execution"
    }
}


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("🤖 Multi-Agent MCP")

    st.caption("Gemini-powered MCP ecosystem")

    st.divider()

    st.subheader("MCP Servers")

    for server_name, server_url in SERVERS.items():

        details = SERVER_DETAILS[server_name]

        status_info = st.session_state.server_status.get(
            server_name,
            {}
        )

        status = status_info.get("status", "not_checked")

        tool_count = status_info.get("tools", 0)

        if status == "connected":

            st.success(
                f"{details['icon']} {server_name.title()} · Online"
            )

            st.caption(
                f"{tool_count} tools discovered"
            )

        elif status == "unavailable":

            st.error(
                f"{details['icon']} {server_name.title()} · Offline"
            )

        else:

            st.warning(
                f"{details['icon']} {server_name.title()} · Not checked"
            )

        st.caption(server_url)

    st.divider()

    st.subheader("Session")

    st.metric(
        "Requests processed",
        st.session_state.total_requests
    )

    if st.button(
        "🗑️ Clear Chat",
        use_container_width=True
    ):

        st.session_state.messages = []
        st.session_state.total_requests = 0

        st.rerun()

    st.divider()

    st.caption("Built using Python · Gemini · MCP · Streamlit")


# ==========================================
# HEADER
# ==========================================

st.markdown(
    '<div class="main-title">Multi-Agent MCP Assistant</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'An intelligent assistant that coordinates filesystem, '
    'database, browser and coding agents using natural language.'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ==========================================
# SERVER OVERVIEW
# ==========================================

st.subheader("System Overview")

columns = st.columns(4)

for column, server_name in zip(columns, SERVERS):

    details = SERVER_DETAILS[server_name]

    status_info = st.session_state.server_status.get(
        server_name,
        {}
    )

    status = status_info.get("status", "not_checked")

    tool_count = status_info.get("tools", 0)

    if status == "connected":
        display_status = "Online"
    elif status == "unavailable":
        display_status = "Offline"
    else:
        display_status = "Not checked"

    with column:

        st.metric(
            label=f"{details['icon']} {server_name.title()}",
            value=display_status,
            delta=(
                f"{tool_count} tools"
                if status == "connected"
                else None
            )
        )


st.divider()


# ==========================================
# CHAT INTERFACE
# ==========================================

st.subheader("💬 AI Assistant")


# ==========================================
# DISPLAY PREVIOUS MESSAGES
# ==========================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message["role"] == "assistant":

            steps = message.get("steps", [])

            if steps:

                with st.expander(
                    f"Execution details ({len(steps)} steps)"
                ):

                    for step in steps:

                        st.markdown(
                            f"**Step {step['step']}: "
                            f"{step['server']}.{step['tool']}**"
                        )

                        if step["status"] == "success":
                            st.success("Execution successful")
                        elif step["status"] == "cancelled":
                            st.warning("Execution cancelled")
                        else:
                            st.error("Execution failed")

                        st.code(
                            step["result"],
                            language="text"
                        )

                        st.divider()


# ==========================================
# CHAT INPUT
# ==========================================

user_request = st.chat_input(
    "Ask your multi-agent assistant..."
)


# ==========================================
# PROCESS USER REQUEST
# ==========================================

if user_request:

    # Save user message.

    st.session_state.messages.append({
        "role": "user",
        "content": user_request
    })

    st.session_state.total_requests += 1

    with st.chat_message("user"):
        st.markdown(user_request)

    with st.chat_message("assistant"):

        # One placeholder prevents duplicated log blocks.

        with st.expander(
            "⚙️ Agent execution logs",
            expanded=True
        ):

            log_placeholder = st.empty()

        logs = []

        def log_callback(message):

            logs.append(str(message))

            # Update the same display instead of creating
            # another Streamlit element.

            log_placeholder.code(
                "\n".join(logs[-40:]),
                language="text"
            )

        try:

            with st.spinner(
                "🤖 Multi-agent system is processing..."
            ):

                result = asyncio.run(
                    run_agent(
                        user_request=user_request,
                        event_callback=log_callback
                    )
                )

            # Update server status.

            st.session_state.server_status = (
                result.get("servers", {})
            )

            # Display final response.

            st.markdown("### Result")

            st.markdown(
                result.get(
                    "response",
                    "No response was generated."
                )
            )

            # Display execution details.

            steps = result.get("steps", [])

            if steps:

                with st.expander(
                    f"🔍 Tool execution results ({len(steps)} steps)",
                    expanded=False
                ):

                    for step in steps:

                        st.markdown(
                            f"**Step {step['step']} — "
                            f"{step['server']}.{step['tool']}**"
                        )

                        if step["status"] == "success":

                            st.success("Successful")

                        elif step["status"] == "cancelled":

                            st.warning("Cancelled")

                        else:

                            st.error("Failed")

                        st.caption("Tool output")

                        st.code(
                            step["result"],
                            language="text"
                        )

                        st.divider()

            # Save assistant message.

            st.session_state.messages.append({
                "role": "assistant",
                "content": result.get(
                    "response",
                    "No response generated."
                ),
                "steps": steps
            })

        except Exception as error:

            

            st.error(
                "An unexpected error occurred. "
                "Please check the application logs."
            )

            st.session_state.messages.append({
                "role": "assistant",
                "content": f"Error: {error_message}",
                "steps": []
            })


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "Multi-Agent MCP Ecosystem | "
    "Powered by Gemini and Model Context Protocol"
)
