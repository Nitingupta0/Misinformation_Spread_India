"""scripts/doctor.py: server identification, key classification, and the verdict it reaches."""

from __future__ import annotations

import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load():
    spec = importlib.util.spec_from_file_location("doctor_cli", ROOT / "scripts" / "doctor.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


doctor = _load()

NETSENTRY_PATHS = {"/v1/check": {}, "/v1/health": {}, "/v1/stories/top": {}, "/v1/coordination/status": {}}


def make_server(routes: dict):
    """Tiny HTTP server. routes: (method, path) -> (status, body_dict_or_None)."""

    class Handler(BaseHTTPRequestHandler):
        def _serve(self, method):
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)
            status, body = routes.get((method, self.path.split("?")[0]), (404, {"detail": "Not Found"}))
            payload = json.dumps(body).encode() if body is not None else b""
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            self._serve("GET")

        def do_POST(self):
            self._serve("POST")

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def netsentry_routes(*, key="k", check=True):
    return {
        ("GET", "/v1/health"): (200, {"status": "ok", "api_version": "v1", "postgres": "degraded"}),
        ("GET", "/openapi.json"): (200, {"info": {"title": "India Fake News Detection API", "version": "1.0.0"},
                                         "paths": NETSENTRY_PATHS if check else {"/v1/health": {}}}),
        ("POST", "/v1/check"): (200, {"label": "FAKE", "confidence": 0.5, "language": "en"}),
        ("GET", "/v1/stories/top"): (200, {"stories": []}),
        ("GET", "/v1/stats/analytics"): (200, {}),
        ("GET", "/v1/coordination/status"): (200, {}),
    }


@pytest.fixture
def servers():
    started = []

    def start(routes):
        server, base = make_server(routes)
        started.append(server)
        return base

    yield start
    for server in started:
        server.shutdown()


class TestIdentify:
    def test_recognises_netsentry(self, servers):
        info = doctor.identify(servers(netsentry_routes()))
        assert info["netsentry"] and info["has_check"] and info["title"] == "India Fake News Detection API"

    def test_recognises_another_fastapi_app(self, servers):
        other = {("GET", "/openapi.json"): (200, {"info": {"title": "some other project", "version": "0.1.0"}, "paths": {"/": {}}})}
        info = doctor.identify(servers(other))
        assert info["reachable"] and not info["netsentry"] and info["title"] == "some other project"

    def test_nothing_listening(self):
        info = doctor.identify("http://127.0.0.1:9")
        assert not info["reachable"] and not info["netsentry"]

    def test_netsentry_without_check_route(self, servers):
        info = doctor.identify(servers(netsentry_routes(check=False)))
        assert info["netsentry"] and info["has_check"] is False


class TestKeyClassification:
    @pytest.mark.parametrize("value,expected", [
        (None, "unset"), ("demo-key-2026", "default"), ("your-secret-key-here", "placeholder"),
        ("", "placeholder"), ("  ChangeMe ", "placeholder"), ("s3cr3t-value", "custom"),
    ])
    def test_classify(self, value, expected):
        assert doctor.classify_key(value) == expected

    def test_read_env_file(self, tmp_path):
        env = tmp_path / ".env"
        env.write_text('# comment\nAPI_MASTER_KEY="abc"\nEMPTY=\nnot a setting\nLOG_LEVEL = INFO\n', encoding="utf-8")
        assert doctor.read_env_file(env) == {"API_MASTER_KEY": "abc", "EMPTY": "", "LOG_LEVEL": "INFO"}
        assert doctor.read_env_file(tmp_path / "missing") == {}


class TestSmokeVerdicts:
    def run(self, base, key="k"):
        report = doctor.Report()
        doctor.smoke_test(report, base, key)
        return report

    def test_healthy_server_passes(self, servers):
        report = self.run(servers(netsentry_routes()))
        assert not report.failed
        assert any("returned a verdict" in title for _lvl, title, _ in report.rows)

    def test_key_rejected_is_explained(self, servers):
        routes = netsentry_routes()
        routes[("POST", "/v1/check")] = (401, {"detail": "Invalid or revoked API key"})
        report = self.run(servers(routes))
        assert report.failed
        text = report.render()
        assert "rejected the API key" in text and "API_MASTER_KEY" in text

    def test_wrong_app_is_named(self, servers):
        other = {("GET", "/openapi.json"): (200, {"info": {"title": "some other project", "version": "0.1.0"}, "paths": {"/": {}}})}
        report = self.run(servers(other))
        assert report.failed and 'some other project' in report.render()

    def test_older_netsentry_without_check_fails(self, servers):
        report = self.run(servers(netsentry_routes(check=False)))
        assert report.failed and "no /v1/check endpoint" in report.render()

    def test_unreachable_fails(self):
        assert self.run("http://127.0.0.1:9").failed

    def test_old_server_without_coordination_is_only_a_warning(self, servers):
        routes = netsentry_routes()
        del routes[("GET", "/v1/coordination/status")]
        report = self.run(servers(routes))
        assert not report.failed
        assert any(lvl == doctor.WARN and "coordination" in title for lvl, title, _ in report.rows)


class TestPortScan:
    def test_scan_separates_netsentry_from_other_services(self, servers):
        ns = servers(netsentry_routes())
        other = servers({("GET", "/openapi.json"): (200, {"info": {"title": "squatter", "version": "1"}, "paths": {}})})
        ports = [int(ns.rsplit(":", 1)[1]), int(other.rsplit(":", 1)[1])]
        report = doctor.Report()
        found = doctor.scan_ports(report, ports=ports)
        assert [f["netsentry"] for f in found] == [True, False]
        assert any(lvl == doctor.WARN and "something else" in title for lvl, title, _ in report.rows)

    def test_scan_with_nothing_running_fails_with_next_step(self):
        report = doctor.Report()
        doctor.scan_ports(report, ports=[9])
        assert report.failed and "python run.py" in report.render()


def test_report_summary_and_exit_semantics():
    report = doctor.Report()
    report.add(doctor.OK, "a")
    report.add(doctor.WARN, "b", "line1\nline2")
    assert not report.failed
    assert "1 ok, 1 warning(s), 0 failed" in report.render()
    report.add(doctor.FAIL, "c")
    assert report.failed


def test_check_extension_reports_features():
    report = doctor.Report()
    doctor.check_extension(report, "http://localhost:8001")
    text = report.render()
    assert "Test connection" in text and "server identification" in text and "local port finder" in text
