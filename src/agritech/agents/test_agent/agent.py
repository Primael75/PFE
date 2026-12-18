"""Test agent of the Agritech pod: answers market price questions with `market_prices`.

It proves that an agent of this pod reaches an Agritech MCP server through
Fred; the Markets agent replaces it.
"""

from pathlib import Path

from fred_sdk import MCPServerRef
from fred_sdk.contracts.models import ReActAgentDefinition, ReActPolicy
from pydantic import Field

# The id of the markets server in the pod's mcp_catalog_external.yaml.
MARKETS_MCP_SERVER_ID = "mcp-agritech-markets"

SYSTEM_PROMPT_PATH = Path(__file__).parent / "prompts" / "system.md"


class MarketsTestAgentDefinition(ReActAgentDefinition):
    agent_id: str = "agritech.test.markets"
    role: str = "Agritech markets test agent"
    description: str = (
        "Test agent of the Agritech pod: answers retail price questions on a "
        "market of the zone with the market_prices tool, and gives its source."
    )
    description_by_lang: dict[str, str] | None = Field(
        default_factory=lambda: {
            "fr": (
                "Agent de test du pod Agritech : répond aux questions de prix de "
                "détail sur un marché de la zone avec l'outil market_prices, et "
                "donne sa source."
            )
        }
    )
    tags: tuple[str, ...] = ("agritech", "markets", "test")
    system_prompt_template: str = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")

    # One axis, one set of tools: locked, so the operator cannot drop it.
    default_mcp_servers: tuple[MCPServerRef, ...] = (
        MCPServerRef(id=MARKETS_MCP_SERVER_ID, locked=True),
    )

    def policy(self) -> ReActPolicy:
        return ReActPolicy(system_prompt_template=self.system_prompt_template)


MARKETS_TEST_AGENT = MarketsTestAgentDefinition()
