# Contributing to NetSentry

Thanks for your interest! The short version:

```bash
git clone https://github.com/Nitingupta0/Misinformation_Spread_India
cd Misinformation_Spread_India
python -m venv .venv && source .venv/bin/activate
make install
make test      # 300+ tests, no external services required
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

The frontend is static HTML + a prebuilt Tailwind stylesheet. After changing classes
or `web/assets/js/tailwind-config.js`, run `make css` and commit
`web/assets/css/tailwind.css`. CI fails if it is stale.

## Pull requests

Branch from `main`, keep PRs focused, and fill in the PR template.
