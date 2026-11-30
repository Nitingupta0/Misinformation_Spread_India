"""The browser extension must be a valid, minimal-permission Manifest V3 package."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

EXT = Path(__file__).resolve().parent.parent / "extension"
MANIFEST = json.loads((EXT / "manifest.json").read_text(encoding="utf-8"))


def _referenced_files() -> list[str]:
    return [MANIFEST["background"]["service_worker"], MANIFEST["action"]["default_popup"],
            MANIFEST["options_ui"]["page"], *MANIFEST["icons"].values(),
            *MANIFEST["action"]["default_icon"].values()]


def test_manifest_v3_basics():
    assert MANIFEST["manifest_version"] == 3
    assert MANIFEST["name"] and MANIFEST["version"]


@pytest.mark.parametrize("rel", _referenced_files())
def test_referenced_files_exist(rel):
    assert (EXT / rel).is_file(), rel


def test_permissions_are_minimal():
    allowed = {"contextMenus", "storage", "activeTab", "scripting"}
    assert set(MANIFEST["permissions"]) <= allowed
    # Broad host access must be optional (user-granted), never install-time.
    assert all(h.startswith(("http://localhost", "http://127.0.0.1")) for h in MANIFEST["host_permissions"])
    # Local development servers may run on any port (8000, 8001, ...).
    assert {"http://localhost/*", "http://127.0.0.1/*"} <= set(MANIFEST["host_permissions"])
    assert "<all_urls>" not in MANIFEST["host_permissions"]


def test_no_remote_code_or_inline_scripts():
    for html in EXT.glob("*.html"):
        text = html.read_text(encoding="utf-8")
        assert not re.search(r'(?:src|href)\s*=\s*["\']https?://', text), f"{html.name} loads remote resources"
        assert "<script>" not in text, f"{html.name} has an inline script (blocked by MV3 CSP)"


def test_untrusted_text_never_hits_innerhtml():
    for js in list(EXT.glob("*.js")) + list((EXT / "lib").glob("*.js")):
        assert "innerHTML" not in js.read_text(encoding="utf-8"), f"{js.name} uses innerHTML"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_js_unit_tests_pass():
    proc = subprocess.run(
        ["node", "--test", *map(str, sorted((EXT / "tests").glob("*.test.mjs")))],  # noqa: S607 - fixed argv
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
