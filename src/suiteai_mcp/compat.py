"""Run on both MCP Python SDK 1.x (FastMCP) and 2.x (MCPServer)."""
from __future__ import annotations

import functools
import os

try:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as Server
    from mcp.server.fastmcp.exceptions import ToolError
    MCP_V2 = False
except ModuleNotFoundError:  # mcp 2.x renamed FastMCP to MCPServer
    from mcp.server.mcpserver import MCPServer as Server
    from mcp.server.mcpserver.exceptions import ToolError
    MCP_V2 = True


def _expose_value_errors(server: Server) -> None:
    """Report ValueError messages (e.g. "Document not found") to the client.

    mcp 2.x hides the text of unexpected exceptions; ToolError keeps it on both versions.
    """
    register = server.tool

    def tool(*args, **kwargs):
        decorator = register(*args, **kwargs)

        def wrap(fn):
            @functools.wraps(fn)
            def guarded(*a, **kw):
                try:
                    return fn(*a, **kw)
                except ValueError as exc:
                    raise ToolError(str(exc)) from exc
            decorator(guarded)
            return fn
        return wrap

    server.tool = tool


def http_settings() -> tuple[str, int]:
    """Listening address for the HTTP transport.

    Defaults to 127.0.0.1:8000. In a container set SUITEAI_HOST=0.0.0.0, and keep the port
    private behind a reverse proxy that adds HTTPS and authentication.
    """
    return os.getenv("SUITEAI_HOST", "127.0.0.1"), int(os.getenv("SUITEAI_PORT", "8000"))


def create(name: str, instructions: str) -> Server:
    if MCP_V2:
        server = Server(name, instructions=instructions)
    else:
        host, port = http_settings()
        server = Server(name, instructions=instructions, stateless_http=True, host=host, port=port)
    _expose_value_errors(server)
    return server


def run_http(server: Server) -> None:
    if MCP_V2:
        host, port = http_settings()
        server.run(transport="streamable-http", stateless_http=True, host=host, port=port)
    else:
        server.run(transport="streamable-http")


def run_stdio(server: Server) -> None:
    """Local transport used by Claude Desktop extensions (.mcpb)."""
    server.run(transport="stdio")
