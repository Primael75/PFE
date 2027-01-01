# core

## Purpose
Shared data model used by every brick: places, observations and
interventions. Every observation carries its provenance.
Also defines the structured output of MCP tools: value, unit, source,
date, uncertainty, and the logging shared by every brick.
Also renders a French answer in Fon, as text and voice (ADR-0003).
The data model, the output format and `language.py` do no I/O; the logging
modules only write to stderr; `gbetche.py` calls the translation service.

## Owner
Project lead (team 3).

## Provides
- `tool_output.py`: the output format of every MCP tool (`SourcedValue`,
  `to_tool_result`, `missing_data`). Used by every MCP server.
- `logging_config.py`: `configure_logging()`, the common log format on
  stderr. Called by the entry point of every MCP server.
- `tool_call_log.py`: `ToolCallLogMiddleware`, one JSON line per tool call
  (see below). Registered by every MCP server.
- `language.py`: `render_fon()`, `speak_fon()`, the checks of ADR-0003 and
  the `LanguageProvider` interface (see "French to Fon").
- `gbetche.py`: `GbetcheClient`, the first provider.
- `language_api.py`: the HTTP service, whose text route is also an MCP tool.

## Status
- `tool_output.py`: `SourcedValue`, `to_tool_result`, `missing_data`.
- `logging_config.py`: `configure_logging()`.
- `tool_call_log.py`: `ToolCallLogMiddleware`.
- `language.py`, `gbetche.py`, `language_api.py`: French to Fon, text and
  voice.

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

## French to Fon, text and voice (ADR-0003)

French is the reference. A French answer gets a Fon text only when every
check passes; otherwise the French comes back alone, with a notice. No axis
translates on its own.

**The interface must display both texts, French and Fon.** A wrong meaning
cannot be detected automatically. In the review of H-T6:

- sentence 6, a safety instruction ("never use a product without a
  technician's advice"), became "never give work to a city worker". It holds
  no figure, so every check passes;
- in sentence 3, "chenille légionnaire" became "military pig".

The French text is therefore always returned, in `french`, and never replaced
by the Fon.

### Run the service

```bash
uv run uvicorn agritech.core.language_api:create_app --factory \
  --host 127.0.0.1 --port 8003
```

- Keep it on 127.0.0.1 for the demonstration: it has no authentication.
- Run a single worker: accepted texts wait for their voice in memory (the
  last 200; a restart forgets them).
- Variables (`.env.example`): `AGRITECH_FON_ENABLED` (on by default; `0`,
  `false`, `no` or `off` returns French only) and
  `AGRITECH_LANGUAGE_ORIGINS` (origins allowed to call it from a browser).

**Warm-up.** On 18 December 2026 the first call to gbetche took 30 s and the
next ones 4 to 9 s. The timeout is 20 s, so a first call may return French.
The 20 s apply to each wait (connecting, then each wait for data), not to the
whole call, which can last longer.
Before a demonstration, repeat this call until `language` is `fon`:

```bash
curl -s http://127.0.0.1:8003/language/fon -H 'Content-Type: application/json' \
  -d '{"text": "Semez le maïs après les premières pluies."}'
```

`/api/status` of gbetche is not enough: it said "ready" just before the 30 s
call.

### How an interface gets the text and the voice

1. Show the agent's French answer at once.
2. `POST /language/fon` with `{"text": "<the French answer>"}`.
3. If `language` is `fon`, show `value` next to `french`. Show `notice` when
   there is one.
4. If `voice_id` is present, `GET /language/fon/{voice_id}/voice` returns the
   audio (WAV, 16 kHz, mono).

| Field | Content |
| --- | --- |
| `value` | The Fon text, or the French text when the Fon is refused |
| `language` | `fon` or `fr`: the language of `value` |
| `french` | The French text, always |
| `notice` | Why there is no Fon text, or no voice; `null` otherwise |
| `voice_available`, `voice_id` | Whether a voice can be asked for, and its id |
| `unit`, `source`, `as_of`, `uncertainty` | The common output format |

The voice route answers 404 for an unknown id, and 503 with a notice when
gbetche fails; the text already shown stays valid. Never call gbetche
directly: the checks would not apply.

The text route is also the MCP tool `render_in_fon`, on `/mcp`. Prefer the
HTTP route, called after the agent's answer: an agent that calls the tool may
rewrite the Fon text after the checks.

### Checks

| Case | Result |
| --- | --- |
| The text seems to hold a telephone number, an email or coordinates | French; nothing is sent |
| A month name in the French text | French; nothing is sent (provisional) |
| A number in words in the French text ("deux sacs") | French; nothing is sent |
| Network failure, timeout, error or empty response | French |
| `translator` is not `local` | French |
| Numbers not identical and in the same order, thousands separator aside | French; includes a figure written as a word in Fon (provisional) |
| A digit in the accepted Fon text | Fon and French, no voice (provisional) |

### Deviations from ADR-0003

| ADR-0003 | What differs | Why, and impact |
| --- | --- | --- |
| Context: no terms of use found | gbetche publishes a [privacy page](https://gbetche.tech/politique-de-confidentialite), updated on 14 December 2026 | Nothing on a rate limit, a service level or how long a typed text is kept: the request for written conditions stands |
| Decision 4: voice "under 1 s" | `/api/speak` took 2.25 s on average and 3.77 s at most, on the 10 sentences, on 18 December 2026 | The text does not wait for the voice, so only the voice comes later |
| Decision 4: the voice is asked for after the text | No voice when the Fon text contains a digit | The voice misreads figures (review of H-T6, sentences 4 and 5) |
| Decision 5: every number is found in the Fon | Also: same order, no added number, no month name or number in words in the French | Swapped prices and lost months would go unnoticed; more answers stay in French |

### Revisit when

Three rules are **provisional**, because they depend on how gbetche behaves
today: French for a figure that the Fon writes as a word, French for a month
name, and no voice when the Fon contains a digit. Revisit them when:

- gbetche is updated; or
- the team gets access to a better French to Fon tool.

In both cases, a Fon speaker reviews the 10 sentences of H-T6 again
(`docs/trials/h-t6-traduction-fon.md`), and a rule is relaxed only if the
review shows it. For the voice of figures, the reviewer must know numbers in
Fon. A new tool means a new adapter that implements
`LanguageProvider`; `language.py` does not change. Each adapter declares what
its review has shown in `abilities` (`ReviewedAbilities`: `number_words`,
`keeps_month_names`, `voice_reads_figures`); the defaults are the strict
rules. gbetche exposes no reliable version, so an update may go unnoticed.

### Known limits

- The meaning of a translation is not checked: a name, or a whole safety
  instruction, may be wrong. Hence the display of both texts.
- The pronunciation cannot be checked automatically; it needs a Fon speaker.
  Judging figures read aloud needs a reviewer who knows numbers in Fon: in
  H-T6, those of sentence 10 could not be judged.
- A person's name or a place cannot be recognised: the caller must not send
  any personal data.
- `translator` is known only after the call: a text refused because it went
  through `google` has already left.
- gbetche always computes a voice with the translation, with no option to
  skip it; it is dropped, but its time is paid.
- A call to the MCP tool logs its input, the French text
  (`ToolCallLogMiddleware`); the HTTP route does not.
