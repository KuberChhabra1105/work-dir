from fastmcp import FastMCP  # library to build MCP server easily

mcp = FastMCP("simple-server")  # create MCP server instance with a name

@mcp.tool()  # this decorator registers function as a tool for the AI to use
def add_numbers(a: int, b: int) -> int:
    return a + b  # simple addition tool, returns sum

@mcp.tool()  # second tool registered same way
def greet_user(name: str) -> str:
    return f"Hello {name}, this message is from MCP server"  # returns greeting

if __name__ == "__main__":
    mcp.run()  # start the MCP server (uses stdio transport by default)