# core

## Purpose
Shared data model used by every brick: places, observations and
interventions. Every observation carries its provenance.
Also defines the structured output of MCP tools: value, unit, source,
date, uncertainty, and the logging shared by every brick.
The data model and the output format do no I/O; the logging modules only
write to stderr.

## Owner
Project lead (team 3).

## Provides
- `tool_output.py`: the output format of every MCP tool (`SourcedValue`,
  `to_tool_result`, `missing_data`). Used by every MCP server.
- `logging_config.py`: `configure_logging()`, the common log format on
  stderr. Called by the entry point of every MCP server.
- `tool_call_log.py`: `ToolCallLogMiddleware`, one JSON line per tool call
  (see below). Registered by every MCP server.

## Status
- `tool_output.py`: `SourcedValue`, `to_tool_result`, `missing_data`.
- `logging_config.py`: `configure_logging()`.
- `tool_call_log.py`: `ToolCallLogMiddleware`.

The data model (places, observations, interventions) is not built yet.

## Tool call log (ENF-13)

### Purpose
One line per call of an Agritech MCP tool, to know which tool was called,
with which inputs, how long it took and whether it succeeded. No tool is
modified: a FastMCP middleware writes the line.

### Enabling it in a server
One line, after the server is created:

```python
from agritech.core.tool_call_log import ToolCallLogMiddleware

mcp = FastMCP(name="agritech-example")
mcp.add_middleware(ToolCallLogMiddleware())
```

### Format
One JSON object per line, fields in this order:

| Field | Content |
|---|---|
| `timestamp` | Start of the call, UTC, ISO 8601. |
| `tool` | Name of the tool. |
| `inputs` | Arguments of the call (`{}` when there are none). |
| `duration_ms` | Duration of the call, integer, in milliseconds. |
| `status` | `ok`, `error` or `exception` (see below). |
| `error` | For `exception` only: class name of the original exception. |

Example:

```json
{"timestamp": "2026-12-04T14:44:16.073034+00:00", "tool": "demo_price", "inputs": {"market": "Market A", "crop": "maize"}, "duration_ms": 3, "status": "ok"}
```

Statuses:

- `ok`: the tool returned a result.
- `error`: the tool returned an explicit error (`is_error=True`, for
  example `missing_data()`).
- `exception`: the tool raised. FastMCP wraps the exception in a
  `ToolError`; `error` holds the class name of the original exception,
  found through `__cause__`. The exception is raised again unchanged: the
  caller receives exactly what it would without the log.

### Never logged
- HTTP headers, the bearer token, the query string.
- The delegation grant (`person`, `run`, `agent`).
- The message of an exception, which may hold data: only its class name.

### Where the lines go
To stderr, through the logger `agritech.tool_calls`, at level INFO. This
logger has its own handler with the format `%(message)s` and does not
propagate to the root logger: each line on stderr is pure JSON, without
the prefix of the common format, and can be read with `json.loads`.
No file is written.

### Limits
- No model cost: it comes from LiteLLM (task M4).
- No per-question log (question, tools, sources, cost): it belongs to the
  agents (sprint 3).
- `inputs` are logged as received: a tool must not take a secret as an
  argument.
- FastMCP itself logs the message and traceback of a tool exception
  (logger `fastmcp.server.server`) and sends the message to the client.
  This log does not change that behaviour.
