"""Executor adapter: runs an approved action on the drone's MCP server.

The server is mavlink-mcp, started without read-only mode and reachable only
by this adapter (never declared in Fred). It asks for `confirm=true` on `arm`
and `takeoff`; the adapter sets it, and only after the gate has approved.
"""

from collections.abc import Mapping
from typing import Any

from fastmcp import Client

CONFIRMED_ACTIONS = frozenset({"arm", "takeoff"})


class McpActionExecutor:
    def __init__(self, transport: Any, *, timeout_s: float = 30.0) -> None:
        self._transport = transport
        self._timeout_s = timeout_s

    async def execute(
        self, action: str, parameters: Mapping[str, Any]
    ) -> Mapping[str, Any]:
        arguments = dict(parameters)
        if action in CONFIRMED_ACTIONS:
            arguments["confirm"] = True
        async with Client(self._transport) as client:
            # raise_on_error is on by default: a refusal from the server is an error.
            result = await client.call_tool(action, arguments, timeout=self._timeout_s)
        if result.structured_content is not None:
            return result.structured_content
        return {
            "text": " ".join(getattr(block, "text", "") for block in result.content)
        }
