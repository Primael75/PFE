"""Sowing agent of the Agritech pod (EF-10): when to sow, and is a proposed date safe.

It calls the Sowing tools (onset_date, sowing_window, sowing_date_check,
crop_suitability) and the weather tool (weather_forecast), and nothing else.
"""

from pathlib import Path

from fred_sdk import MCPServerRef
from fred_sdk.contracts.models import ReActAgentDefinition, ReActPolicy
from pydantic import Field

# The ids of the two servers in the pod's mcp_catalog_external.yaml.
SOWING_MCP_SERVER_ID = "mcp-agritech-sowing"
WEATHER_MCP_SERVER_ID = "mcp-agritech-weather"

SYSTEM_PROMPT_PATH = Path(__file__).parent / "prompts" / "system.md"


class SowingAgentDefinition(ReActAgentDefinition):
    agent_id: str = "agritech.sowing"
    role: str = "Agritech sowing agent"
    description: str = (
        "Advises when to sow in a commune of the zone: the usual sowing window "
        "and the false-start risk of each date, the 14-day weather forecast, "
        "and whether a date proposed by the user leaves the crop enough rainy "
        "season. Every figure comes from a tool, with its source."
    )
    description_by_lang: dict[str, str] | None = Field(
        default_factory=lambda: {
            "fr": (
                "Conseille quand semer dans une commune de la zone : la fenêtre de "
                "semis habituelle et le risque de faux départ de chaque date, la "
                "météo des 14 jours, et si une date proposée par l'utilisateur "
                "laisse assez de saison des pluies à la culture. Chaque chiffre "
                "vient d'un outil, avec sa source."
            )
        }
    )
    tags: tuple[str, ...] = ("agritech", "sowing")
    system_prompt_template: str = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")

    # The servers of the axis only, locked so that the operator cannot drop them.
    default_mcp_servers: tuple[MCPServerRef, ...] = (
        MCPServerRef(id=SOWING_MCP_SERVER_ID, locked=True),
        MCPServerRef(id=WEATHER_MCP_SERVER_ID, locked=True),
    )

    def policy(self) -> ReActPolicy:
        return ReActPolicy(system_prompt_template=self.system_prompt_template)


SOWING_AGENT = SowingAgentDefinition()
