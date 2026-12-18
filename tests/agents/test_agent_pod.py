import pytest

pytest.importorskip("fred_sdk", reason="needs the agents group")
pytest.importorskip("fred_runtime", reason="needs the agents group")

from agritech.agents.registry import REGISTRY
from agritech.agents.test_agent.agent import (
    MARKETS_MCP_SERVER_ID,
    MARKETS_TEST_AGENT,
    SYSTEM_PROMPT_PATH,
)

TEST_AGENT_ID = "agritech.test.markets"


def test_registry_contains_the_test_agent():
    assert TEST_AGENT_ID in REGISTRY
    assert REGISTRY[TEST_AGENT_ID] is MARKETS_TEST_AGENT


def test_registry_keys_are_the_agent_ids():
    assert all(key == agent.agent_id for key, agent in REGISTRY.items())


def test_test_agent_declares_only_the_markets_server():
    servers = MARKETS_TEST_AGENT.default_mcp_servers
    assert [server.id for server in servers] == [MARKETS_MCP_SERVER_ID]
    assert MARKETS_MCP_SERVER_ID == "mcp-agritech-markets"


def test_test_agent_declares_no_other_tool():
    assert MARKETS_TEST_AGENT.declared_tool_refs == ()


def test_prompt_file_exists_and_is_not_empty():
    assert SYSTEM_PROMPT_PATH.suffix == ".md"
    assert SYSTEM_PROMPT_PATH.read_text(encoding="utf-8").strip()


def test_policy_uses_the_prompt_file():
    prompt = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
    assert MARKETS_TEST_AGENT.policy().system_prompt_template == prompt


def test_sdk_inspection_shows_the_markets_server():
    inspection = MARKETS_TEST_AGENT.inspect()
    assert inspection.agent_id == TEST_AGENT_ID
    assert [server.id for server in inspection.default_mcp_servers] == [
        MARKETS_MCP_SERVER_ID
    ]


def test_app_module_imports_without_reading_a_configuration():
    from agritech.agents import main

    assert callable(main.create_app)
