"""One JSON line per call of an Agritech MCP tool (ENF-13)."""

import json
import logging
import sys
import time
from datetime import UTC, datetime

from fastmcp.exceptions import ToolError
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.tools import ToolResult
from mcp.types import CallToolRequestParams

LOGGER_NAME = "agritech.tool_calls"

logger = logging.getLogger(LOGGER_NAME)


def _install_handler() -> None:
    # Own handler, no propagation: each line on stderr must be pure JSON,
    # without the prefix of the common format. The marker avoids a duplicate
    # handler if the module is loaded again.
    if any(getattr(h, "_agritech_tool_calls", False) for h in logger.handlers):
        return
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(message)s"))
    handler._agritech_tool_calls = True
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


_install_handler()


class ToolCallLogMiddleware(Middleware):
    """Write one line per tool call, without changing what the caller receives."""

    async def on_call_tool(
        self,
        context: MiddlewareContext[CallToolRequestParams],
        call_next: CallNext[CallToolRequestParams, ToolResult],
    ) -> ToolResult:
        # Only the tool arguments are logged: never headers, token or grant.
        line = {
            "timestamp": datetime.now(UTC).isoformat(),
            "tool": context.message.name,
            "inputs": context.message.arguments or {},
        }
        start = time.perf_counter()
        try:
            result = await call_next(context)
        except Exception as exc:
            line["duration_ms"] = _elapsed_ms(start)
            line["status"] = "exception"
            line["error"] = _origin_class_name(exc)
            _write(line)
            raise
        line["duration_ms"] = _elapsed_ms(start)
        line["status"] = "error" if result.is_error else "ok"
        _write(line)
        return result


def _elapsed_ms(start: float) -> int:
    return int((time.perf_counter() - start) * 1000)


def _origin_class_name(exc: BaseException) -> str:
    # fastmcp wraps the tool's exception in a ToolError; the class of the
    # original one says what failed. The message is never logged: it may hold data.
    while isinstance(exc, ToolError) and exc.__cause__ is not None:
        exc = exc.__cause__
    return type(exc).__name__


def _write(line: dict) -> None:
    logger.info(json.dumps(line, ensure_ascii=False, default=str))
