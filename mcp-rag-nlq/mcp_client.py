import asyncio
import os
import json
import cohere
from dotenv import load_dotenv
from fastmcp import Client

load_dotenv()

# load server config from JSON file
with open("server_config.json") as f:
    SERVER_CONFIG = json.load(f)

class SmartAgent:

    def __init__(self):
        # initialize cohere client and empty state
        self.co = cohere.ClientV2(api_key=os.getenv("COHERE_API_KEY"))
        self.mcp_client = None
        self.tools = []

    async def initialize(self):
        # read server details from config
        # connect to MCP server and fetch available tools
        server = SERVER_CONFIG["mcpServers"]["SmartAgent"]
        script_path = server["args"][0]  # gets "mcp_server.py" from config

        self.mcp_client = Client(script_path)  # FastMCP handles python execution internally
        await self.mcp_client.__aenter__()

        # get tools list from MCP server
        mcp_tools = await self.mcp_client.list_tools()
        print("MCP Server connected.")
        print("Tools available:", [t.name for t in mcp_tools])

        # convert MCP tool format → Cohere tool format
        self.tools = [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.inputSchema
                }
            }
            for t in mcp_tools
        ]

    async def run(self, question: str):
        print(f"\nQuestion: {question}")
        print("-" * 50)

        # step 1: send question + tools to LLM — LLM decides which tools to call
        messages = [{"role": "user", "content": question}]

        first_response = self.co.chat(
        model="command-r-plus-08-2024",
        messages=[{"role": "system", "content": "You are a smart assistant. Always use tools to answer — never answer from memory. If a question has multiple parts, call all relevant tools needed to answer completely."}, *messages],
        tools=self.tools
        )

        tool_results = []
        response = first_response

        # keep looping until Cohere stops calling tools and gives final answer
        while response.message.tool_calls:
            for tool_call in response.message.tool_calls:
                name = tool_call.function.name
                args = json.loads(tool_call.function.arguments)
                print(f"LLM selected tool: {name}")

                raw_output = await self.mcp_client.call_tool(name, args)  # call MCP tool
                content = raw_output.content[0].text if raw_output.content else "No result"

                tool_results.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": content
                })

            # add assistant + tool results to message history
            messages.append({
                "role": "assistant",
                "tool_calls": response.message.tool_calls,
                "content": ""
            })
            messages.extend(tool_results)

            # ask Cohere again — it may call more tools or give final answer
            response = self.co.chat(
                model="command-r-plus-08-2024",
                messages=[{"role": "system", "content": "Based on the tool results, give a clear and friendly answer. If more tools are needed, call them."}, *messages],
                tools=self.tools
            )

        # Cohere done with tools — print final answer
        if response.message.content:
            print(f"\nAnswer: {response.message.content[0].text}")
        else:
            print("\nNo answer generated.")
    async def close(self):
        await self.mcp_client.__aexit__(None, None, None)


async def main():
    agent = SmartAgent()
    await agent.initialize()  # connect MCP + fetch tools

    await agent.run("Explain photosynthesis and also who earns the most?")

    await agent.close()


asyncio.run(main())