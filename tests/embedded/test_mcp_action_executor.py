import asyncio

import pytest
from fastmcp import FastMCP

from agritech.embedded.mcp_executor import McpActionExecutor


def drone_server(received: list) -> FastMCP:
    """A stand-in for mavlink-mcp: records what reaches it."""
    server = FastMCP("fake-drone")

    @server.tool
    def takeoff(altitude_m: float = 10.0, confirm: bool = False) -> dict:
        received.append(("takeoff", altitude_m, confirm))
        if not confirm:
            raise ValueError("takeoff requires explicit confirmation")
        return {"took_off": True, "altitude_m": altitude_m}

    @server.tool
    def land() -> dict:
        received.append(("land",))
        return {"landed": True}

    return server


def test_the_executor_confirms_the_actions_that_require_it():
    received: list = []
    executor = McpActionExecutor(drone_server(received))

    result = asyncio.run(executor.execute("takeoff", {"altitude_m": 2.0}))

    assert received == [("takeoff", 2.0, True)]
    assert result == {"took_off": True, "altitude_m": 2.0}


def test_the_executor_does_not_add_confirm_to_other_actions():
    received: list = []
    executor = McpActionExecutor(drone_server(received))

    asyncio.run(executor.execute("land", {}))

    assert received == [("land",)]


def test_a_refusal_from_the_drone_server_reaches_the_gate_as_an_error():
    executor = McpActionExecutor(drone_server([]))

    with pytest.raises(Exception, match="not_a_tool|Unknown tool|unknown"):
        asyncio.run(executor.execute("not_a_tool", {}))
