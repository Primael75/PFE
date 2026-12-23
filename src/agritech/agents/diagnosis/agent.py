"""Diagnosis agent of the Agritech pod (task K6).

From a photo of a cashew, cassava, maize or tomato leaf, it calls
`diagnose_photo`, finds the team's plant health sheet of the class in the
"Fiches phytosanitaires" library and answers from that sheet only, with a
referral to a technician (EF-15, EF-18).
"""

from pathlib import Path

from fred_sdk import MCPServerRef
from fred_sdk.contracts.models import (
    ReActAgentDefinition,
    ReActPolicy,
    ToolRefRequirement,
)
from fred_sdk.support.builtins import TOOL_REF_KNOWLEDGE_SEARCH
from pydantic import Field

# The id of the diagnosis server in the pod's mcp_catalog_external.yaml.
DIAGNOSIS_MCP_SERVER_ID = "mcp-agritech-diagnosis"

SYSTEM_PROMPT_PATH = Path(__file__).parent / "prompts" / "system.md"


class DiagnosisAgentDefinition(ReActAgentDefinition):
    agent_id: str = "agritech.diagnosis"
    role: str = "Agritech plant health diagnosis agent"
    description: str = (
        "Suspects a disease or pest on a photo of a cashew, cassava, maize or "
        "tomato leaf with the diagnose_photo tool, and gives what the team's "
        "plant health sheet says to do, to be confirmed by a technician."
    )
    description_by_lang: dict[str, str] | None = Field(
        default_factory=lambda: {
            "fr": (
                "Suspecte une maladie ou un ravageur sur la photo d'une feuille "
                "de cajou, de manioc, de maïs ou de tomate avec l'outil "
                "diagnose_photo, et donne la conduite à tenir de la fiche "
                "phytosanitaire de l'équipe, à faire confirmer par un technicien."
            )
        }
    )
    tags: tuple[str, ...] = ("agritech", "diagnosis")
    system_prompt_template: str = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")

    # One axis, one set of tools: locked, so the operator cannot drop it.
    default_mcp_servers: tuple[MCPServerRef, ...] = (
        MCPServerRef(id=DIAGNOSIS_MCP_SERVER_ID, locked=True),
    )
    # The plant health sheets are documents of a Fred library, searched with
    # Fred's own tool, not with an Agritech MCP server.
    declared_tool_refs: tuple[ToolRefRequirement, ...] = (
        ToolRefRequirement(
            tool_ref=TOOL_REF_KNOWLEDGE_SEARCH,
            description=(
                "Search the selected 'Fiches phytosanitaires' library for the "
                "plant health sheet of a class returned by diagnose_photo, or "
                "for a disease the user asks about."
            ),
        ),
    )

    def policy(self) -> ReActPolicy:
        return ReActPolicy(system_prompt_template=self.system_prompt_template)


DIAGNOSIS_AGENT = DiagnosisAgentDefinition()
