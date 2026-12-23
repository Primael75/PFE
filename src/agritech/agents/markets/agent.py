"""Markets agent: compares selling options with `market_prices` and `net_price` (EF-22)."""

from pathlib import Path

from fred_sdk import MCPServerRef
from fred_sdk.contracts.models import ReActAgentDefinition, ReActPolicy
from pydantic import Field

# The id of the markets server in the pod's mcp_catalog_external.yaml.
MARKETS_MCP_SERVER_ID = "mcp-agritech-markets"

SYSTEM_PROMPT_PATH = Path(__file__).parent / "prompts" / "system.md"


class MarketsAgentDefinition(ReActAgentDefinition):
    agent_id: str = "agritech.markets"
    role: str = "Agritech markets agent"
    description: str = (
        "Gives the retail prices of the zone's markets and compares the net "
        "price of selling now, storing or selling on another market, with its "
        "assumptions and sources."
    )
    description_by_lang: dict[str, str] | None = Field(
        default_factory=lambda: {
            "fr": (
                "Donne les prix de détail des marchés de la zone et compare le "
                "prix net de la vente immédiate, du stockage ou de la vente sur "
                "un autre marché, avec ses hypothèses et ses sources."
            )
        }
    )
    tags: tuple[str, ...] = ("agritech", "markets")
    system_prompt_template: str = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")

    # One axis, one set of tools: locked, so the operator cannot drop it.
    default_mcp_servers: tuple[MCPServerRef, ...] = (
        MCPServerRef(id=MARKETS_MCP_SERVER_ID, locked=True),
    )

    def policy(self) -> ReActPolicy:
        return ReActPolicy(system_prompt_template=self.system_prompt_template)


MARKETS_AGENT = MarketsAgentDefinition()
