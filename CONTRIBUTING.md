# Contributing to NetSentry

Thanks for your interest! The short version:

```bash
git clone https://github.com/Nitingupta0/Misinformation_Spread_India
cd Misinformation_Spread_India
python -m venv .venv && source .venv/bin/activate
make install
make test      # 500+ tests, no external services required
make demo      # http://localhost:8000
```

## Ground rules

- **Graceful degradation is a design requirement.** Postgres, Redis, Qdrant, Groq and
  the embedding model can all be absent; the API must keep answering. Don't add a
  hard dependency on any of them.
- **Honesty over polish.** Scores shown to users must be labelled for what they are
  (e.g. the temporal signal is a heuristic, not a trained TGN). Weak-coverage
  languages must keep their `coverage_warning`.
- **Fusion weights are frozen** (`config/settings.py`: 0.35 / 0.20 / 0.30 / 0.15)
  unless the maintainers agree to change them.
- **No TF-IDF for multilingual text** – it silently fails on Indic scripts; use the
  multilingual embedder.
- Tests first where practical; keep `make test` and `make lint` green.

## Web UI

The frontend is static HTML + vanilla JS in `web/`, guarded by
`tests/test_frontend_static.py` (ids, assets, a11y). Run it after any markup change.
The browser extension lives in `extension/` (`node --test extension/tests/*.test.mjs`).

## Pull requests

Branch from `main`, keep PRs focused, and fill in the PR template.
