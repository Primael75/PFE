"""HTTP service of the Fon rendering, case B of the template (ADR-0003).

The interface asks for the text, then for the voice of an accepted text. Only
the text route is also an MCP tool: audio must never reach a model's context.
Configuration, by environment variable:
- AGRITECH_FON_ENABLED: "0", "false", "no" or "off" to return French only;
- AGRITECH_LANGUAGE_ORIGINS: origins of the interface, separated by commas.
"""

import os
import threading
import uuid
from collections import OrderedDict
from datetime import date

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastmcp import FastMCP
from fastmcp.server.providers.openapi import MCPType, RouteMap
from pydantic import BaseModel

from agritech.core.gbetche import GbetcheClient
from agritech.core.language import (
    NOTICE_DISABLED,
    FonRendering,
    LanguageProvider,
    french_only,
    render_fon,
    speak_fon,
)
from agritech.core.logging_config import configure_logging
from agritech.core.tool_call_log import ToolCallLogMiddleware

# Accepted texts waiting for their voice. In memory: run a single worker.
MAX_PENDING_VOICES = 200

api = FastAPI(title="agritech-language-api")
provider: LanguageProvider | None = None  # created on first use, replaced in tests
_accepted: OrderedDict[str, FonRendering] = OrderedDict()
_lock = threading.Lock()


class FrenchText(BaseModel):
    text: str


class FonAnswer(FonRendering):
    voice_id: str | None = None


def _get_provider() -> LanguageProvider:
    global provider
    with _lock:
        if provider is None:
            provider = GbetcheClient()
        return provider


def _fon_enabled() -> bool:
    value = os.environ.get("AGRITECH_FON_ENABLED", "").strip().lower()
    return value not in {"0", "false", "no", "off"}


def _remember(rendering: FonRendering) -> str:
    voice_id = uuid.uuid4().hex
    with _lock:
        _accepted[voice_id] = rendering
        while len(_accepted) > MAX_PENDING_VOICES:
            _accepted.popitem(last=False)
    return voice_id


@api.post("/language/fon", tags=["mcp"], operation_id="render_in_fon")
def render_in_fon(body: FrenchText) -> FonAnswer:
    """Render a final French answer in Fon. `french` is always the reference and
    must be shown with the Fon text. When a check fails, `language` is "fr" and
    `notice` says why. Never rewrite the Fon text. Send no name, telephone
    number or location of a user."""
    if not _fon_enabled():
        rendering = french_only(body.text, NOTICE_DISABLED, date.today())
    else:
        rendering = render_fon(body.text, _get_provider(), date.today())
    voice_id = _remember(rendering) if rendering.voice_available else None
    return FonAnswer(**rendering.model_dump(), voice_id=voice_id)


@api.get("/language/fon/{voice_id}/voice", response_class=Response)
def read_voice(voice_id: str) -> Response:
    """Voice of a Fon text accepted by `render_in_fon`."""
    with _lock:
        rendering = _accepted.get(voice_id)
    if rendering is None:
        raise HTTPException(status_code=404, detail="Voix inconnue ou expirée.")
    result = speak_fon(rendering, _get_provider())
    if result.voice is None:
        raise HTTPException(status_code=503, detail=result.notice)
    return Response(content=result.voice.audio, media_type=result.voice.mime)


mcp = FastMCP.from_fastapi(
    app=api,
    name="agritech-language",
    route_maps=[
        RouteMap(tags={"mcp"}, mcp_type=MCPType.TOOL),
        RouteMap(mcp_type=MCPType.EXCLUDE),
    ],
)
mcp.add_middleware(ToolCallLogMiddleware())


def create_app() -> FastAPI:
    """Build the application served by uvicorn: the API, and MCP on /mcp."""
    configure_logging()
    mcp_app = mcp.http_app(path="/mcp", stateless_http=True, json_response=True)
    app = FastAPI(
        title=api.title,
        routes=[*mcp_app.routes, *api.routes],
        lifespan=mcp_app.lifespan,
    )
    origins = os.environ.get("AGRITECH_LANGUAGE_ORIGINS", "").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in origins if origin.strip()],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    return app
