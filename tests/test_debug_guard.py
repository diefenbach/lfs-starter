"""The shop refuses to start with DEBUG on for a public host, e.g. when a ``.env`` copied from ``.env.example``
ends up on the server: debug pages would show code and settings, and the development secret key would be live."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent


def load_settings(tmp_path: Path, show: str = "DEBUG", **variables: str) -> subprocess.CompletedProcess:
    """Load a copy of the project's settings (without any ``.env``) in a fresh interpreter with ``variables`` and
    print the setting ``show``."""
    shutil.copytree(PROJECT / "project", tmp_path / "project")
    environ = {key: value for key, value in os.environ.items() if not key.startswith("DJANGO_")}
    environ["PYTHONPATH"] = os.pathsep.join([str(tmp_path), os.environ.get("PYTHONPATH", "")])
    return subprocess.run(
        [sys.executable, "-c", f"import project.settings as s; print(s.{show})"],
        cwd=tmp_path,
        env={**environ, **variables},
        capture_output=True,
        text=True,
    )


def test_debug_with_a_public_host_refuses_to_start(tmp_path):
    result = load_settings(tmp_path, DJANGO_DEBUG="true", DJANGO_ALLOWED_HOSTS="shop.example.com")

    assert result.returncode != 0
    assert "DJANGO_DEBUG" in result.stderr


def test_debug_on_localhost_starts(tmp_path):
    result = load_settings(tmp_path, DJANGO_DEBUG="true", DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1")

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "True"


def test_debug_with_0000_starts(tmp_path):
    """``runserver 0.0.0.0:8000`` (the Docker demo) prints http://0.0.0.0:8000/; that Host header only comes from a
    browser on the same machine, so it is local."""
    result = load_settings(tmp_path, DJANGO_DEBUG="true", DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1,0.0.0.0")

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "True"


def test_default_allowed_hosts_include_0000(tmp_path):
    result = load_settings(tmp_path, show="ALLOWED_HOSTS", DJANGO_DEBUG="true")

    assert result.returncode == 0, result.stderr
    assert "'0.0.0.0'" in result.stdout
