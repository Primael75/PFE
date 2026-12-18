import pytest

pytest.importorskip("fred_sdk", reason="needs the agents group")
pytest.importorskip("fred_runtime", reason="needs the agents group")

from agritech.agents.registry import REGISTRY


def test_registry_lists_the_agents_of_the_pod():
    assert set(REGISTRY) == {"agritech.markets"}


def test_registry_keys_are_the_agent_ids():
    assert all(key == agent.agent_id for key, agent in REGISTRY.items())


def test_app_module_imports_without_reading_a_configuration():
    from agritech.agents import main

    assert callable(main.create_app)
