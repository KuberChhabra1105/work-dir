import asyncio  # needed because MCP client works asynchronously
from fastmcp import Client  # library to connect to an MCP server

async def main():
    client = Client("mcp_server.py")  # point client to our server file

    async with client:  # opens connection to the server
        tools = await client.list_tools()  # ask server what tools it has
        print("Available tools:", [t.name for t in tools])  # show tool names

        result1 = await client.call_tool("add_numbers", {"a": 5, "b": 3})  # call add tool
        print("Add result:", result1.content)  # print result from server

        result2 = await client.call_tool("greet_user", {"name": "Kuby"})  # call greet tool
        print("Greet result:", result2.content)  # print result from server

asyncio.run(main())  # run the async main function