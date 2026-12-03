"""Check that a local NetSentry setup actually works, and say what to fix if it does not.

    python scripts/doctor.py                 # scan local ports, test the server it finds
    python scripts/doctor.py --url http://localhost:8001 --key my-key

Standard library only, so it runs before dependencies are installed and on Windows.
It reads nothing private: the API key is never printed, only whether it looks like the
default, a placeholder, or a custom value. Exit code is 1 if any check FAILED.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import socket
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO_KEY = "demo-key-2026"
PLACEHOLDER_KEYS = {"your-secret-key-here", "changeme", "change-me", ""}
SCAN_PORTS = (*range(8000, 8011), 8080)
SAMPLE_CLAIM = "BREAKING!!! Free laptops for ALL students, share before they delete this!!!"

OK, WARN, FAIL, INFO = "OK", "WARN", "FAIL", "INFO"


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, str, str]] = []

    def add(self, level: str, title: str, detail: str = "") -> None:
        self.rows.append((level, title, detail))

    @property
    def failed(self) -> bool:
        return any(level == FAIL for level, _, _ in self.rows)

    def render(self) -> str:
        lines = []
        for level, title, detail in self.rows:
            lines.append(f"[{level:<4}] {title}")
            for extra in filter(None, detail.split("\n")):
                lines.append(f"       {extra}")
        counts = {lvl: sum(1 for r in self.rows if r[0] == lvl) for lvl in (OK, WARN, FAIL)}
        lines.append("")
        lines.append(f"Summary: {counts[OK]} ok, {counts[WARN]} warning(s), {counts[FAIL]} failed")
        return "\n".join(lines)


# --------------------------------------------------------------------------- helpers
def http(method: str, url: str, *, key: str | None = None, body: dict | None = None, timeout: float = 4.0):
    """Return (status, parsed_json_or_text, error). Never raises."""
    headers = {}
    data = None
    if key:
        headers["X-API-Key"] = key
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", "replace")
            status = response.status
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        status = exc.code
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        return None, None, str(getattr(exc, "reason", exc))
    try:
        return status, json.loads(raw), None
    except ValueError:
        return status, raw[:200], None


def port_open(port: int, host: str = "127.0.0.1", timeout: float = 0.25) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def identify(base: str) -> dict:
    """What is listening at ``base``? Never raises."""
    status, health, error = http("GET", f"{base}/v1/health", timeout=2.0)
    info = {
        "base": base,
        "reachable": status is not None,
        "error": error,
        "netsentry": bool(status == 200 and isinstance(health, dict) and health.get("api_version") == "v1"
                          and "status" in health),
        "health": health if isinstance(health, dict) else None,
        "title": None, "version": None, "has_check": None,
    }
    o_status, doc, _ = http("GET", f"{base}/openapi.json", timeout=2.0)
    if o_status == 200 and isinstance(doc, dict) and "paths" in doc:
        info["title"] = (doc.get("info") or {}).get("title")
        info["version"] = (doc.get("info") or {}).get("version")
        info["has_check"] = "/v1/check" in doc["paths"]
    return info


def classify_key(value: str | None) -> str:
    if value is None:
        return "unset"
    if value == DEMO_KEY:
        return "default"
    if value.strip().lower() in PLACEHOLDER_KEYS:
        return "placeholder"
    return "custom"


def read_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        values[name.strip()] = value.strip().strip("\"'")
    return values


# ---------------------------------------------------------------------------- checks
def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(ROOT), *args],  # noqa: S607 - fixed argv; git resolved from PATH
        capture_output=True, text=True, timeout=5, check=False,
    )
    return result.stdout.strip()


def check_environment(report: Report) -> None:
    report.add(INFO, f"Python {platform.python_version()} on {platform.system()} {platform.release()}")
    if sys.version_info < (3, 11):
        report.add(FAIL, "Python 3.11 or newer is required", "Create the virtualenv with a newer interpreter.")
    try:
        commit = _git("log", "-1", "--format=%h %s")
        branch = _git("rev-parse", "--abbrev-ref", "HEAD")
        if commit:
            report.add(INFO, f"Repository at {branch}: {commit}")
    except (OSError, subprocess.SubprocessError):
        report.add(INFO, "git not available; cannot show the checked-out commit")


def check_dependencies(report: Report) -> None:
    required = ["fastapi", "uvicorn", "pydantic", "sqlalchemy", "aiohttp", "numpy", "networkx", "sklearn", "yaml"]
    optional = {
        "sentence_transformers": "multilingual embeddings (verdicts fall back to heuristics without it)",
        "qdrant_client": "fact-check retrieval (needs a running Qdrant)",
        "torch": "temporal models",
    }
    missing = [m for m in required if importlib.util.find_spec(m) is None]
    if missing:
        report.add(FAIL, f"Missing required packages: {', '.join(missing)}", "Run: pip install -r requirements.txt")
    else:
        report.add(OK, "Required Python packages are installed")
    for module, why in optional.items():
        if importlib.util.find_spec(module) is None:
            report.add(WARN, f"Optional package '{module}' is not installed", why)


def check_env_file(report: Report) -> str:
    """Returns the key class the server will most likely use when started from this folder."""
    values = read_env_file(ROOT / ".env")
    if not (ROOT / ".env").is_file():
        report.add(OK, "No .env file", f"run.py will use the default development key '{DEMO_KEY}' unless API_MASTER_KEY is set.")
        return "default"
    kind = classify_key(values.get("API_MASTER_KEY"))
    if kind == "placeholder":
        report.add(
            FAIL, ".env sets API_MASTER_KEY to a placeholder value",
            f"The website and the browser extension send '{DEMO_KEY}', so every request would get 401.\n"
            f"Fix: delete that line (or set API_MASTER_KEY={DEMO_KEY}) and restart the server.",
        )
    elif kind == "custom":
        report.add(WARN, ".env sets a custom API_MASTER_KEY",
                   "The extension (Options) and this script (--key) must use the same key. The website only auto-fills the default key.")
    elif kind == "default":
        report.add(OK, ".env uses the default development key")
    else:
        report.add(OK, ".env does not set API_MASTER_KEY", f"run.py will use '{DEMO_KEY}'.")
    return kind


def scan_ports(report: Report, ports=SCAN_PORTS) -> list[dict]:
    found = []
    for port in ports:
        if not port_open(port):
            continue
        info = identify(f"http://localhost:{port}")
        found.append(info)
        if info["netsentry"]:
            report.add(OK, f"Port {port}: NetSentry API", f"{info['title']} {info['version']} - health: {info['health']}")
        elif info["reachable"]:
            what = f'"{info["title"]}" {info["version"]}' if info["title"] else "an unidentified service"
            report.add(WARN, f"Port {port}: something else is listening ({what})",
                       "If this port is meant for NetSentry, stop that program or start NetSentry on another port: python run.py --port 8001")
        else:
            report.add(WARN, f"Port {port}: open but did not answer HTTP")
    if not found:
        report.add(FAIL, "No server is listening on ports 8000-8010 or 8080",
                   "Start NetSentry in another terminal:  python run.py --seed-demo")
    return found


def smoke_test(report: Report, base: str, key: str) -> None:
    ident = identify(base)
    if not ident["reachable"]:
        report.add(FAIL, f"Cannot reach {base}", ident["error"] or "")
        return
    if not ident["netsentry"]:
        report.add(FAIL, f"{base} is not the NetSentry API",
                   f'It identifies itself as "{ident["title"]}".' if ident["title"] else "It has no /v1/health.")
        return
    if ident["has_check"] is False:
        report.add(FAIL, f"{base} has no /v1/check endpoint", "Probably an older NetSentry version: pull the latest code and restart.")
        return

    report.add(OK, f"Smoke test target: {base}", f"degraded services are fine: {ident['health']}")

    status, body, error = http("POST", f"{base}/v1/check", key=key, body={"text": SAMPLE_CLAIM}, timeout=60)
    if error:
        report.add(FAIL, "POST /v1/check could not complete", error)
    elif status == 200 and isinstance(body, dict) and body.get("label") in {"FAKE", "REAL", "UNVERIFIED"}:
        report.add(OK, "POST /v1/check returned a verdict",
                   f"label={body['label']} confidence={body.get('confidence')} language={body.get('language')}")
    elif status in (401, 403):
        report.add(FAIL, "POST /v1/check rejected the API key (401/403)",
                   "The key you are sending does not match the server's API_MASTER_KEY.\n"
                   f"Start the server without API_MASTER_KEY (default '{DEMO_KEY}'), or pass --key / set it in the extension Options.")
    elif status == 429:
        report.add(WARN, "POST /v1/check was rate limited (429)", "Wait a minute and retry.")
    else:
        report.add(FAIL, f"POST /v1/check returned HTTP {status}", str(body)[:200])

    for path in ("/v1/stories/top?n=1", "/v1/stats/analytics", "/v1/coordination/status"):
        status, _body, error = http("GET", f"{base}{path}", key=key)
        if error:
            report.add(FAIL, f"GET {path} could not complete", error)
        elif status == 200:
            report.add(OK, f"GET {path}")
        elif status == 404 and "coordination" in path:
            report.add(WARN, f"GET {path} returned 404", "This server predates the coordination feature: pull the latest code and restart.")
        else:
            report.add(FAIL if status != 429 else WARN, f"GET {path} returned HTTP {status}")


def check_extension(report: Report, base: str | None) -> None:
    manifest = ROOT / "extension" / "manifest.json"
    if not manifest.is_file():
        report.add(FAIL, "extension/manifest.json is missing", "Is this the latest checkout of the Nitin branch?")
        return
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except ValueError as exc:
        report.add(FAIL, "extension/manifest.json is not valid JSON", str(exc))
        return
    api = (ROOT / "extension" / "lib" / "api.js").read_text(encoding="utf-8")
    features = [name for name, marker in (("Test connection", "testConnection"), ("server identification", "identifyServer"),
                                          ("local port finder", "findLocalServer")) if marker in api]
    report.add(OK, f"Extension {data.get('version')} found in {manifest.parent}",
               "Has: " + (", ".join(features) if features else "none of the recent diagnostics (old version)"))
    if "identifyServer" not in api:
        report.add(WARN, "This copy of the extension is older than the diagnostics build", "Pull the latest Nitin branch, then reload the extension.")
    host_perms = data.get("host_permissions", [])
    if "http://localhost/*" not in host_perms:
        report.add(WARN, "The extension only has permission for specific local ports", "Pull the latest code: it allows any local port.")
    if base:
        report.add(INFO, "In the extension: reload it at chrome://extensions, then Options -> address "
                         f"{base} -> key -> Test connection")


# ------------------------------------------------------------------------------ main
def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", help="NetSentry address to test (default: auto-detect on local ports)")
    parser.add_argument("--key", default=os.getenv("NETSENTRY_KEY", DEMO_KEY), help="API key to test with")
    parser.add_argument("--no-scan", action="store_true", help="skip the local port scan")
    args = parser.parse_args(argv)

    report = Report()
    check_environment(report)
    check_dependencies(report)
    check_env_file(report)

    target = args.url.rstrip("/") if args.url else None
    if not args.no_scan and not target:
        found = scan_ports(report)
        netsentry = [f for f in found if f["netsentry"]]
        if len(netsentry) > 1:
            report.add(WARN, "More than one NetSentry server is running",
                       "Testing the first: " + ", ".join(f["base"] for f in netsentry))
        if netsentry:
            target = netsentry[0]["base"]
        elif found:
            report.add(FAIL, "No NetSentry server found, but other services are using local ports",
                       "Start NetSentry on a free port: python run.py --seed-demo --port 8001")
    if target:
        smoke_test(report, target, args.key)
    check_extension(report, target)

    print(report.render())
    return 1 if report.failed else 0


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    raise SystemExit(run())


if __name__ == "__main__":
    main()
