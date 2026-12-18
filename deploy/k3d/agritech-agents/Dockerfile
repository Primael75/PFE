# The Agritech agent pod, run by Fred's agent-pod chart (deploy/k3d/values.yaml).
# Built from the repository root by deploy/k3d/build:
#
#   docker build -f deploy/k3d/agritech-agents/Dockerfile -t agritech-agents:<tag> .
#
# Only the `agents` group is installed: no dev tools, no torch, no rasterio.

ARG PYTHON_IMAGE=python:3.12-slim

FROM ghcr.io/astral-sh/uv:0.13.15 AS uv

# -----------------------------------------------------------------------------
# Build: the virtual environment, from the committed lock only.
# -----------------------------------------------------------------------------
FROM ${PYTHON_IMAGE} AS builder

# git: Fred's libraries come from a pinned commit of its repository, not PyPI
# (DEPENDANCES.md, group `agents`).
RUN apt-get update && \
    apt-get install -y --no-install-recommends git ca-certificates && \
    rm -rf /var/lib/apt/lists/*

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /src

# Third-party dependencies first: this layer changes only with the lock.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --group agents --no-install-project

# Then the project itself, not editable: the image keeps no source tree.
COPY src ./src
RUN uv sync --frozen --no-dev --group agents --no-editable

# -----------------------------------------------------------------------------
# Runtime: the environment only, run as a non-root user.
# -----------------------------------------------------------------------------
FROM ${PYTHON_IMAGE}

ARG USER_NAME=agritech
ARG USER_ID=1000
ARG GROUP_ID=1000

# The chart's podSecurityContext runs as UID/GID 1000.
RUN groupadd -g ${GROUP_ID} ${USER_NAME} && \
    useradd -u ${USER_ID} -g ${GROUP_ID} -m ${USER_NAME}

COPY --from=builder --chown=${USER_ID}:${GROUP_ID} /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

# The chart mounts configuration.yaml and extraConfigFiles under /app/config/;
# fred-runtime reads them relative to this directory.
WORKDIR /app

USER ${USER_NAME}

EXPOSE 8000

# Host and port come from configuration.yaml (agritech/agents/__main__.py).
ENTRYPOINT ["python", "-m", "agritech.agents"]
