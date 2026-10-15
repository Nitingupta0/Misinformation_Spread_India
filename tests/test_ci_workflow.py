from __future__ import annotations

from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "ci.yml"
REPO = Path(__file__).resolve().parents[1]


def _content() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _parsed() -> dict:
    return yaml.safe_load(_content())


def test_ci_workflow_exists_and_is_valid_yaml():
    assert WORKFLOW.is_file()
    doc = _parsed()
    assert set(doc["jobs"]) >= {"lint", "test", "docker"}


def test_ci_has_concurrency_control():
    content = _content()
    assert "concurrency:" in content
    assert "cancel-in-progress: true" in content


def test_ci_lints_with_ruff():
    import re

    assert re.search(r"ruff(@\S+)? check", _content())


def test_ci_installs_cpu_torch_to_skip_cuda_wheel():
    assert "download.pytorch.org/whl/cpu" in _content()


def test_ci_tests_multiple_python_versions():
    content = _content()
    assert "python-version" in content
    assert '"3.11"' in content and '"3.12"' in content


def test_ci_enforces_coverage():
    content = _content()
    assert "--cov=" in content
    assert "--cov-fail-under=" in content
    assert "--cov-fail-under=60" in content
    assert "--cov-report=xml" in content


def test_ci_validates_docker_compose():
    assert "docker compose config" in _content()


def test_ci_builds_docker_image():
    assert "docker build" in _content()


def test_ci_uses_pinned_action_versions():
    content = _content()
    assert "actions/checkout@v4" in content
    assert "astral-sh/setup-uv@v5" in content


def test_ci_does_not_reference_stale_branches():
    assert "Nitin" not in _content()


def test_ci_jobs_wait_for_lint():
    doc = _parsed()
    assert doc["jobs"]["test"].get("needs") == ["lint"]
    assert doc["jobs"]["docker"].get("needs") == ["lint"]


def test_requirements_pins_transformer_stack():
    # 2026-10-15: unpinned transformers floated to 5.18+, which calls
    # torch.accelerator at import and breaks with torch 2.5.1.
    reqs = (REPO / "requirements.txt").read_text()
    assert "transformers==" in reqs
    assert "sentence-transformers==" in reqs
