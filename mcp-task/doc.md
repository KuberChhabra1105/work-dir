# MCP (Model Context Protocol) — Learning Doc

## What is MCP?
MCP is a standard protocol that lets AI applications connect to external tools
and data sources in a common, consistent way.

Before MCP, every AI app needed custom integration code for every tool
(Gmail, Database, Slack, etc.). MCP solves this by giving one common
"language" that any AI app and any tool can both speak.

## Problem it Solves
- Without MCP: N apps x M tools = N x M custom integrations
- With MCP: N apps + M tools = N + M integrations (much less duplicate work)

## Core Concepts

### Participants
- MCP Host: the AI application that manages everything (e.g. Claude Desktop)
- MCP Client: connects to one specific MCP server (lives inside the host)
- MCP Server: provides tools/data to the client

### Layers
- Data Layer: defines what is being communicated (JSON-RPC based — tools, resources, prompts)
- Transport Layer: defines how it travels (Stdio for local, Streamable HTTP for remote)

### Primitives (what a server can expose)
- Tools: functions the AI can call to perform actions
- Resources: data the AI can read for context
- Prompts: ready-made templates for structuring interactions

## Setup Used
- Created folder: mcp-task
- Created a virtual environment (venv)
- Installed: fastmcp (via pip)

## Implementation
- mcp_server.py: created an MCP server using FastMCP, registered two tools
  (add_numbers, greet_user) using the @mcp.tool() decorator
- mcp_client.py: created an MCP client that connects to the server,
  lists available tools, and calls them with arguments
- Ran mcp_client.py successfully — tools were discovered and executed correctly

## How it Works (Flow)
1. Client connects to server and both negotiate capabilities (initialize handshake)
2. Client asks server "what tools do you have" (tools/list)
3. Server responds with tool names, descriptions, and input schema
4. Client calls a tool with arguments (tools/call)
5. Server executes the tool and returns a structured result (TextContent)

## MCP vs Normal API/Tool-Calling
- Normal API: each tool needs custom code, AI must be told manually about each endpoint
- MCP: standard protocol, AI discovers tools dynamically via tools/list,
  no need to hardcode tool details into the AI app

## Tools/Capabilities Explored
- FastMCP server creation (@mcp.tool() decorator)
- FastMCP client (async connection, list_tools, call_tool)
- FastMCP CLI commands (list, call, inspector — for manual testing)

## Learnings
- MCP follows the same basic client-server idea as Part 1, but client lives
  inside an AI application instead of being a separate end-user program
- Tool discovery happens dynamically, so new tools can be added without
  changing the AI app's code
- FastMCP makes building MCP servers/clients much simpler than writing
  raw JSON-RPC messages by hand