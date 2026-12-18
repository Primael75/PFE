import importlib.machinery
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

BUILD = Path(__file__).resolve().parents[2] / "deploy" / "k3d" / "build"

INSPECT = [
    {
        "RootFS": {"Type": "layers", "Layers": ["sha256:abc"]},
        "Config": {"Entrypoint": ["python", "-m", "agritech.agents"]},
        "Os": "linux",
        "Architecture": "amd64",
    }
]


def load_build():
    # The hook has no .py extension: load it with an explicit source loader.
    loader = importlib.machinery.SourceFileLoader("k3d_build", str(BUILD))
    spec = importlib.util.spec_from_loader("k3d_build", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class FakeDocker:
    def __init__(self, build_returncode=0):
        self.build_returncode = build_returncode
        self.commands = []

    def run(self, command, **kwargs):
        self.commands.append(command)
        if command[:2] == ["docker", "build"]:
            kwargs["stdout"].write("step 1\nstep 2\n")
            return subprocess.CompletedProcess(command, self.build_returncode)
        return subprocess.CompletedProcess(command, 0)

    def check_output(self, command, **kwargs):
        self.commands.append(command)
        return json.dumps(INSPECT)


@pytest.fixture
def build_module():
    return load_build()


def test_build_hook_is_executable():
    assert BUILD.stat().st_mode & 0o111


def test_build_writes_the_content_tagged_image(build_module, monkeypatch, tmp_path):
    docker = FakeDocker()
    monkeypatch.setattr(build_module.subprocess, "run", docker.run)
    monkeypatch.setattr(build_module.subprocess, "check_output", docker.check_output)

    reference = build_module.build(Path("/repo"), tmp_path, "k3d-fred-123")

    tag = reference.split(":", 1)[1]
    assert reference.startswith("agritech-agents:k3d-")
    assert (tmp_path / "images.txt").read_text() == reference + "\n"
    values = json.loads((tmp_path / "images.yaml").read_text())
    assert values == {"image": {"repository": "agritech-agents", "tag": tag}}
    build_command = docker.commands[0]
    assert build_command[-1] == "/repo"
    assert "agritech-agents:k3d-fred-123" in build_command
    assert [
        "docker",
        "tag",
        "agritech-agents:k3d-fred-123",
        reference,
    ] in docker.commands


def test_content_tag_ignores_the_build_tag(build_module, monkeypatch):
    docker = FakeDocker()
    monkeypatch.setattr(build_module.subprocess, "check_output", docker.check_output)
    assert build_module.content_tag("agritech-agents:a") == build_module.content_tag(
        "agritech-agents:b"
    )


def test_failed_build_writes_no_images(build_module, monkeypatch, tmp_path):
    docker = FakeDocker(build_returncode=1)
    monkeypatch.setattr(build_module.subprocess, "run", docker.run)

    with pytest.raises(RuntimeError, match="docker build failed"):
        build_module.build(Path("/repo"), tmp_path, "local")

    assert not (tmp_path / "images.txt").exists()
    assert not (tmp_path / "images.yaml").exists()


def test_main_requires_k3d_app_out(build_module, monkeypatch):
    monkeypatch.delenv("K3D_APP_OUT", raising=False)
    assert build_module.main() == 2
