"""The Markets agent's definition, and its prompt against the tools it names.

Offline: the model's behaviour is checked in Fred (docs/trials/agent-markets.md).
"""

import asyncio
import re
from pathlib import Path

import pytest

pytest.importorskip("fred_sdk", reason="needs the agents group")
pytest.importorskip("fred_runtime", reason="needs the agents group")

from fastmcp import Client

import agritech.agents
from agritech.agents.markets.agent import (
    MARKETS_AGENT,
    MARKETS_MCP_SERVER_ID,
    SYSTEM_PROMPT_PATH,
)
from agritech.agents.registry import REGISTRY
from agritech.markets.mcp_server import load_price_settings, mcp
from agritech.markets.prices import DEFAULT_VARIETY

PROMPT = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
README = Path(agritech.agents.__file__).with_name("README.md")
OPTIONS = {"sell_now", "store", "other_market"}


def section(title: str) -> str:
    return PROMPT.split(f"## {title}\n")[1].split("\n## ")[0]


def server_tools() -> dict[str, set[str]]:
    async def read():
        async with Client(mcp) as client:
            return await client.list_tools()

    return {t.name: set(t.input_schema["properties"]) for t in asyncio.run(read())}


def test_registry_serves_the_markets_agent():
    assert REGISTRY["agritech.markets"] is MARKETS_AGENT


def test_agent_declares_only_the_markets_server():
    servers = MARKETS_AGENT.inspect().default_mcp_servers
    assert [server.id for server in servers] == [MARKETS_MCP_SERVER_ID]
    assert MARKETS_MCP_SERVER_ID == "mcp-agritech-markets"
    assert MARKETS_AGENT.declared_tool_refs == ()


def test_policy_uses_the_markdown_prompt():
    assert SYSTEM_PROMPT_PATH.suffix == ".md"
    assert PROMPT.strip()
    assert MARKETS_AGENT.policy().system_prompt_template == PROMPT


def test_readme_lists_the_agent_with_every_tool_of_its_server():
    rows = [
        line
        for line in README.read_text(encoding="utf-8").splitlines()
        if line.startswith("| `agritech.markets`")
    ]
    assert len(rows) == 1
    _, _, server, tools = [cell.strip() for cell in rows[0].strip("|").split("|")]
    assert server == f"`{MARKETS_MCP_SERVER_ID}`"
    assert set(re.findall(r"`(\w+)`", tools)) == set(server_tools())


def test_prompt_products_and_varieties_are_those_of_zone_a():
    listed = {}
    for line in section("Products covered in zone A (`zone-a`)").splitlines():
        if line.startswith("- "):
            product, *varieties = re.findall(r"`(\w+)`", line)
            listed[product] = {DEFAULT_VARIETY, *varieties}
    profile = load_price_settings("zone-a").products
    assert listed == {product: set(names) for product, names in profile.items()}


def test_prompt_names_only_what_the_server_knows():
    tools = server_tools()
    products = load_price_settings("zone-a").products
    varieties = {v for names in products.values() for v in names}
    known = set(tools) | set().union(*tools.values()) | OPTIONS
    known |= set(products) | varieties | {"zone-a"}
    named = set(re.findall(r"`([^`]+)`", PROMPT))
    assert named <= known
    assert set(tools) | OPTIONS <= named


def test_prompt_names_no_country_and_no_currency():
    # Both depend on the zone: the tools return them, the prompt does not.
    assert not re.search(r"\b(benin|xof|f?cfa)\b", PROMPT, re.IGNORECASE)


def test_prompt_option_names_are_those_net_price_returns(monkeypatch):
    # Every value is given, so that the call reads no price file.
    monkeypatch.delenv("AGRITECH_PRICES_DIR", raising=False)
    arguments = {
        "product": "maize",
        "quantity_kg": 100,
        "market": "Here",
        "store_months": 1,
        "other_market": "There",
        "overrides": {"price": 100, "other_price": 120, "future_price": 110},
    }

    async def call():
        async with Client(mcp) as client:
            return await client.call_tool("net_price", arguments)

    assert set(asyncio.run(call()).structured_content["options"]) == OPTIONS


def test_prompt_holds_no_figure_the_model_could_copy():
    without_list_numbers = re.sub(r"(?m)^\d+\. ", "", PROMPT)
    assert not re.search(r"\d", without_list_numbers)
