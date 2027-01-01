import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

K3D = Path(__file__).resolve().parents[2] / "deploy" / "k3d"
VALUES = yaml.safe_load((K3D / "values.yaml").read_text())
IDENTITIES = yaml.safe_load((K3D / "identities.yaml").read_text())
CONFIGURATION = VALUES["configuration"]
CONFIG_FILES = VALUES["extraConfigFiles"]
PLATFORM_PROMPT = K3D / "platform_prompt.json"
FRED_VALUES = K3D / "fred-values.yaml"
CONTROL_PLANE = ("control-plane-backend", "control-plane-worker")
MARKETS_SERVER = "mcp-agritech-markets"

# Variables the pod reads from Secrets; the loader only checks they are set.
POD_ENV = {
    "KEYCLOAK_AGRITECH_AGENTS_CLIENT_SECRET": "test",
    "FRED_POSTGRES_PASSWORD": "test",
    "OPENSEARCH_PASSWORD": "test",
    "OPENFGA_API_TOKEN": "test",
    "OPENAI_API_KEY": "test",
}


def env_entries():
    return {entry["name"]: entry for entry in VALUES["extraEnvVars"]}


def test_base_url_is_canonical():
    assert re.fullmatch(r"(/[a-z0-9-]+)+", CONFIGURATION["app"]["base_url"])


def test_m2m_secret_is_read_from_the_identity_secret():
    m2m = CONFIGURATION["security"]["m2m"]
    (client,) = IDENTITIES["clients"]
    assert m2m["client_id"] == client["id"] == "agritech-agents"
    entry = env_entries()[m2m["secret_env_var"]]
    assert entry["valueFrom"]["secretKeyRef"] == {
        "name": "fred-secrets",
        "key": client["secret"],
        "optional": False,
    }


def test_identity_grants_match_delegation():
    (client,) = IDENTITIES["clients"]
    assert "app/service_agent" in client["grants"]
    if CONFIGURATION["security"]["delegation"]["act_for_people"]:
        assert "fred-delegation/delegation_caller" in client["grants"]


def test_credentials_come_only_from_secrets():
    plain = {"COLUMNS", "SSL_CERT_FILE"}
    for name, entry in env_entries().items():
        if name in plain:
            continue
        assert "value" not in entry, name
        ref = entry["valueFrom"]["secretKeyRef"]
        assert ref["name"] in {"fred-secrets", "fred-model-credentials"}, name


def test_markets_server_is_reached_on_the_cluster_host():
    servers = {s["id"]: s for s in CONFIG_FILES["mcp_catalog_external.yaml"]["servers"]}
    assert servers[MARKETS_SERVER]["url"] == "http://host.k3d.internal:8002/mcp"
    assert servers[MARKETS_SERVER]["auth_mode"] == "no_token"


MODEL_PROFILES = {
    p["profile_id"]: p for p in CONFIG_FILES["models_catalog.yaml"]["profiles"]
}


def test_diagnosis_server_reads_photos_for_the_person():
    servers = {s["id"]: s for s in CONFIG_FILES["mcp_catalog_external.yaml"]["servers"]}
    assert (
        servers["mcp-agritech-diagnosis"]["url"] == "http://host.k3d.internal:8078/mcp"
    )
    assert servers["mcp-agritech-diagnosis"]["auth_mode"] == "delegated"


def test_models_default_to_deepseek_and_mistral_has_vision():
    catalog = CONFIG_FILES["models_catalog.yaml"]
    assert catalog["default_profile_by_capability"]["chat"] == "chat.cloud.deepseek"
    assert set(MODEL_PROFILES) == {
        "chat.mistral.small",
        "chat.mistral.medium",
        "chat.local.qwen",
        "chat.cloud.deepseek",
    }
    for profile_id in ("chat.mistral.small", "chat.mistral.medium"):
        assert MODEL_PROFILES[profile_id]["supports_vision"] is True


def test_local_model_is_ollama_on_the_cluster_host_without_thinking():
    profile = MODEL_PROFILES["chat.local.qwen"]
    model = profile["model"]
    # Native provider: Fred sends no API key to Ollama.
    assert model["provider"] == "ollama"
    assert not {"api_key", "openai_api_key"} & set(model["settings"])
    assert model["settings"]["base_url"] == "http://host.k3d.internal:11434"
    # Thinking is the model's default; Fred keeps this key when reasoning is off.
    assert model["settings"]["reasoning"] is False
    assert model["settings"]["num_ctx"] == profile["context_window_tokens"]
    assert profile["supports_thinking"] is False
    assert profile["supports_vision"] is False


def test_cloud_model_goes_through_the_host_ollama_without_thinking():
    profile = MODEL_PROFILES["chat.cloud.deepseek"]
    model = profile["model"]
    assert profile["model_display_name"] == "DeepSeek V4.1 Flash (Ollama Cloud)"
    assert model["provider"] == "ollama"
    assert model["name"] == "deepseek-v4.1-flash:1214-cloud"
    # The host's Ollama signs in to Ollama Cloud: no key in the profile.
    assert set(model["settings"]) == {"base_url", "reasoning"}
    assert model["settings"]["base_url"] == "http://host.k3d.internal:11434"
    assert model["settings"]["reasoning"] is False
    # num_ctx has no effect on a cloud model; the window is the model's own.
    assert profile["context_window_tokens"] == 1048576
    assert profile["supports_thinking"] is False
    assert profile["supports_vision"] is False


def test_platform_prompt_is_added_by_the_helmfile():
    helmfile = (K3D / "helmfile.yaml.gotmpl").read_text()
    assert (
        'platform_prompt.json: {{ readFile "platform_prompt.json" | toJson }}'
        in helmfile
    )
    prompt = json.loads(PLATFORM_PROMPT.read_text())
    assert prompt["platform_instructions"].strip()


def check_catalog_sources(configuration):
    sources = {
        s["runtime_id"]: s for s in configuration["platform"]["runtime_catalog_sources"]
    }
    assert set(sources) == {"fred-agents", "agritech-agents"}
    app = CONFIGURATION["app"]
    source = sources[app["runtime_id"]]
    assert source["ingress_prefix"] == app["base_url"]
    service = f"http://{VALUES['fullnameOverride']}.fred.svc.cluster.local:80"
    assert source["base_url"] == service + app["base_url"]
    # The Control Plane refuses a pod's maintenance calls from any other client.
    m2m = CONFIGURATION["security"]["m2m"]
    assert source["preparation_client_id"] == m2m["client_id"]
    assert sources["fred-agents"]["preparation_client_id"] == "agentic"


@pytest.mark.parametrize("component", CONTROL_PLANE)
def test_fred_registers_the_pod_and_keeps_its_own_agents(component):
    fred = yaml.safe_load(FRED_VALUES.read_text())
    check_catalog_sources(fred["applications"][component]["configuration"])


def test_fred_chart_gives_both_entries_to_both_components():
    # Offline, as below: helm pull oci://ghcr.io/thalesgroup/fred-helm/fred
    # --version 3.21.0 --untar -d <dir>, then FRED_CHART=<dir>/fred.
    chart = os.environ.get("FRED_CHART")
    if not chart or not shutil.which("helm"):
        pytest.skip("needs helm and FRED_CHART (a local fred 3.21.0 chart)")
    command = ["helm", "template", "fred", chart, "-n", "fred", "-f", str(FRED_VALUES)]
    # Off by default in the chart; the factory's values turn the worker on.
    command += ["--set", "applications.control-plane-worker.enabled=true"]
    rendered = subprocess.run(command, capture_output=True, text=True, check=False)
    assert rendered.returncode == 0, rendered.stderr
    config_maps = {
        doc["metadata"]["name"]: doc["data"]
        for doc in yaml.safe_load_all(rendered.stdout)
        if doc and doc["kind"] == "ConfigMap"
    }
    for component in CONTROL_PLANE:
        data = config_maps[f"{component}-back"]
        check_catalog_sources(yaml.safe_load(data["configuration.yaml"]))


def test_no_tailnet_address_in_the_deployment():
    # The repository is public: tailnet addresses (100.64.0.0/10, *.ts.net) stay out.
    tailnet = re.compile(
        r"\b100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+\b|\.ts\.net\b"
    )
    for path in K3D.rglob("*"):
        if path.is_file():
            assert not tailnet.search(path.read_text(errors="replace")), path


def test_fred_runtime_loads_the_pod_configuration(monkeypatch, tmp_path):
    pytest.importorskip("fred_runtime", reason="needs the agents group")
    from fred_runtime.app import load_agent_pod_config
    from fred_runtime.model_routing import load_model_catalog

    from agritech.agents.diagnosis.agent import DIAGNOSIS_MCP_SERVER_ID
    from agritech.agents.test_agent.agent import MARKETS_MCP_SERVER_ID

    # The chart writes configuration and extraConfigFiles as YAML under
    # /app/config/; reproduce that layout and run the pod's own loader.
    config = tmp_path / "config"
    config.mkdir()
    (config / "configuration.yaml").write_text(yaml.safe_dump(CONFIGURATION))
    for name, content in CONFIG_FILES.items():
        (config / name).write_text(yaml.safe_dump(content))
    shutil.copy(PLATFORM_PROMPT, config / "platform_prompt.json")
    monkeypatch.chdir(tmp_path)
    for name, value in POD_ENV.items():
        monkeypatch.setenv(name, value)
    for name in ("CONFIG_FILE", "ENV_FILE", "FRED_MCP_CATALOG_FILE"):
        monkeypatch.delenv(name, raising=False)

    loaded = load_agent_pod_config()

    assert loaded.app.runtime_id == "agritech-agents"
    assert loaded.security.profile == "c3"
    servers = loaded.get_mcp_configuration().servers
    assert [server.id for server in servers] == [
        MARKETS_MCP_SERVER_ID,
        DIAGNOSIS_MCP_SERVER_ID,
    ]
    assert loaded.get_platform_prompt_file() is not None
    catalog = load_model_catalog(config / "models_catalog.yaml")
    # Fred removes only reasoning_effort when a turn does not reason.
    from fred_runtime.model_routing.contracts import without_reasoning_settings

    profiles = {p.profile_id: p for p in catalog.profiles}
    for profile_id in ("chat.local.qwen", "chat.cloud.deepseek"):
        model = profiles[profile_id].model
        assert model.provider == "ollama"
        assert without_reasoning_settings(model).settings["reasoning"] is False


def test_helm_template_renders_the_chart():
    # The chart is published as OCI; this test stays offline and renders a
    # local copy: helm pull oci://ghcr.io/thalesgroup/fred-helm/agent-pod
    # --version 3.21.0 --untar -d <dir>, then AGENT_POD_CHART=<dir>/agent-pod.
    chart = os.environ.get("AGENT_POD_CHART")
    if not chart or not shutil.which("helm"):
        pytest.skip("needs helm and AGENT_POD_CHART (a local agent-pod 3.21.0 chart)")
    rendered = subprocess.run(
        [
            "helm",
            "template",
            "agritech-agents",
            chart,
            "-n",
            "fred",
            "-f",
            str(K3D / "values.yaml"),
            # What helmfile.yaml.gotmpl adds with readFile.
            "--set-file",
            f"extraConfigFiles.platform_prompt\\.json={PLATFORM_PROMPT}",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert rendered.returncode == 0, rendered.stderr
    kinds = re.findall(r"^kind: (\w+)", rendered.stdout, flags=re.MULTILINE)
    assert sorted(kinds) == ["ConfigMap", "Deployment", "Ingress", "Service"]
    assert "platform_prompt.json: |" in rendered.stdout
