"""ASGI application of the Agritech agent pod, built by fred-runtime."""

from fastapi import FastAPI
from fred_runtime.app import AgentPodConfig, create_agent_app, load_agent_pod_config

from agritech.agents.registry import REGISTRY


def create_app(config: AgentPodConfig | None = None) -> FastAPI:
    # A factory, not a module-level app: importing this module must not read
    # the pod's configuration (tests, `uvicorn --factory`).
    return create_agent_app(
        registry=REGISTRY,
        config=config if config is not None else load_agent_pod_config(),
    )
