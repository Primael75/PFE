"""The agents served by the Agritech pod, keyed by agent id.

ADR-0002, decision 5: the coordinator and the axis agents share this pod,
since an agent can only call agents of its own pod.
"""

from fred_sdk.contracts.models import GraphAgentDefinition, ReActAgentDefinition

from agritech.agents.diagnosis.agent import DIAGNOSIS_AGENT
from agritech.agents.test_agent.agent import MARKETS_TEST_AGENT

AgentDefinition = ReActAgentDefinition | GraphAgentDefinition


def build_registry() -> dict[str, AgentDefinition]:
    agents: tuple[AgentDefinition, ...] = (MARKETS_TEST_AGENT, DIAGNOSIS_AGENT)
    return {agent.agent_id: agent for agent in agents}


REGISTRY: dict[str, AgentDefinition] = build_registry()
