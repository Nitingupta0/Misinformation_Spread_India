"""
Static-page tests — every FastAPI-served frontend page must respond.
Covers the three redesigned pages (/, /evaluator, /monitoring) plus the
placeholder page (/soon) used by not-yet-implemented buttons.

No backends needed: pages are served as static files from web/.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)

PAGES = [
    ("/", "index.html"),
    ("/evaluator", "evaluator.html"),
    ("/monitoring", "monitoring.html"),
    ("/soon", "soon.html"),
]


class TestStaticPages:
    def test_all_pages_serve_html(self):
        for path, expected_file in PAGES:
            resp = client.get(path)
            assert resp.status_code == 200, f"{path} returned {resp.status_code}"
            assert resp.headers["content-type"].startswith("text/html"), path
            assert resp.text.strip(), f"{path} returned empty body"

    def test_soon_page_has_placeholder_copy(self):
        resp = client.get("/soon")
        assert resp.status_code == 200
        assert "Way too eager for our product" in resp.text
        assert "active developement" in resp.text

    def test_unknown_page_404(self):
        resp = client.get("/definitely-not-a-page")
        assert resp.status_code == 404

class TestSelfContainedFrontend:
    """The UI must work offline: no runtime Tailwind/JS CDN dependency."""

    def test_pages_do_not_use_runtime_cdn_scripts(self):
        for path, _ in PAGES:
            html = client.get(path).text
            assert "cdn.tailwindcss.com" not in html, path
            assert "cdn.jsdelivr.net" not in html, path

    def test_built_assets_are_served(self):
        for asset in ("/assets/css/tailwind.css", "/assets/css/style.css", "/assets/js/vendor/anime.min.js"):
            resp = client.get(asset)
            assert resp.status_code == 200, asset
            assert resp.content, asset
