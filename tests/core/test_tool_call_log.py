import io
import json
import logging
from datetime import datetime, timedelta

import pytest
from fastmcp import Client, FastMCP
from fastmcp.tools import ToolResult

from agritech.core import tool_call_log
from agritech.core.tool_call_log import LOGGER_NAME, ToolCallLogMiddleware
from agritech.core.tool_output import missing_data

mcp = FastMCP(name="tool-call-log-test")
mcp.add_middleware(ToolCallLogMiddleware())


@mcp.tool
def double(value: int) -> int:
    return value * 2


@mcp.tool
def no_price(market: str) -> ToolResult:
    return missing_data(f"No price for {market}.")


@mcp.tool
def broken(market: str) -> int:
    raise RuntimeError("detail that must not be logged")


@pytest.fixture
def lines(caplog):
    # The logger does not propagate (pure JSON on stderr), so caplog's
    # handler is attached to it directly for the duration of the test. Other
    # loggers (fastmcp's own error log) are filtered out.
    logger = logging.getLogger(LOGGER_NAME)
    logger.addHandler(caplog.handler)
    yield lambda: [
        json.loads(r.getMessage()) for r in caplog.records if r.name == LOGGER_NAME
    ]
    logger.removeHandler(caplog.handler)


def _own_handlers():
    logger = logging.getLogger(LOGGER_NAME)
    return [h for h in logger.handlers if getattr(h, "_agritech_tool_calls", False)]


@pytest.mark.anyio
async def test_successful_call_writes_one_ok_line(lines):
    async with Client(mcp) as client:
        await client.call_tool("double", {"value": 21})
    [line] = lines()
    assert line["status"] == "ok"
    assert line["tool"] == "double"
    assert line["inputs"] == {"value": 21}
    assert isinstance(line["duration_ms"], int)
    assert line["duration_ms"] >= 0
    assert datetime.fromisoformat(line["timestamp"]).utcoffset() == timedelta(0)
    assert "error" not in line


@pytest.mark.anyio
async def test_missing_data_writes_one_error_line(lines):
    async with Client(mcp) as client:
        await client.call_tool("no_price", {"market": "Market Z"}, raise_on_error=False)
    [line] = lines()
    assert line["status"] == "error"
    assert line["tool"] == "no_price"
    assert "error" not in line


@pytest.mark.anyio
async def test_exception_writes_one_line_and_still_reaches_the_client(lines):
    async with Client(mcp) as client:
        result = await client.call_tool(
            "broken", {"market": "Market A"}, raise_on_error=False
        )
    assert result.is_error
    [line] = lines()
    assert line["status"] == "exception"
    assert line["error"] == "RuntimeError"
    assert "must not be logged" not in json.dumps(line)


@pytest.mark.anyio
async def test_one_line_per_call(lines):
    async with Client(mcp) as client:
        await client.call_tool("double", {"value": 1})
        await client.call_tool("double", {"value": 2})
    assert [line["inputs"] for line in lines()] == [{"value": 1}, {"value": 2}]


@pytest.mark.anyio
async def test_fields_follow_the_documented_order(lines):
    async with Client(mcp) as client:
        await client.call_tool("broken", {"market": "Market A"}, raise_on_error=False)
    [line] = lines()
    assert list(line) == [
        "timestamp",
        "tool",
        "inputs",
        "duration_ms",
        "status",
        "error",
    ]


@pytest.mark.anyio
async def test_written_line_is_pure_json():
    [handler] = _own_handlers()
    stream = io.StringIO()
    previous = handler.setStream(stream)
    try:
        async with Client(mcp) as client:
            await client.call_tool("double", {"value": 3})
    finally:
        handler.setStream(previous)
    [written] = stream.getvalue().splitlines()
    assert json.loads(written)["tool"] == "double"


def test_handler_is_installed_only_once():
    tool_call_log._install_handler()
    tool_call_log._install_handler()
    assert len(_own_handlers()) == 1
    assert logging.getLogger(LOGGER_NAME).propagate is False
