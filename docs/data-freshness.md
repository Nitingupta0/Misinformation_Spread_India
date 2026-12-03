# Keeping the knowledge base current (and freezing it for a demo)

The check recognises claims that a fact-checker has already ruled on. It cannot judge a claim nobody has checked, so what it
can recognise depends on how recent the stored fact-checks are. The 14 RSS feeds only expose the newest items, a
stopped ingester leaves a gap, and the imported datasets are from 2020-2021. This page is the order of work to close the gap
and then stop all writes before a presentation.

## 1. Find out what is reachable (1 minute, writes nothing)

```bash
python scripts/probe_feeds.py          # which feeds answer, and how old is the newest item in each
python scripts/refresh_kb.py --report-only   # how fresh is the stored KB, per source
```

## 2. Pull what the feeds offer (one run, no loop)

```bash
python scripts/refresh_kb.py --max-pages 6    # archive pages (newest first) of every source + one feed pass
python scripts/refresh_kb.py --max-pages 6 --no-feeds   # same without the RSS pass, if Groq rate limits get in the way
```

The old backfill checkpoint is moved aside (not deleted) so the newest pages are fetched again; stored items are overwritten
with identical data, not duplicated.

## 3. More sources: Google Fact Check Tools API (free key, optional)

It aggregates the ClaimReview markup most fact-checkers publish, so it reaches publishers that have no feed in this project.
Create a key: Google Cloud console, new project, enable "Fact Check Tools API", Credentials, API key. No billing.

```bash
python scripts/import_factcheck_api.py --days 45            # report only: counts, publishers, newest date, skipped ratings
python scripts/import_factcheck_api.py --days 45 --apply    # store them
```

## 4. Guaranteed coverage for the claims you will demonstrate

Whatever the feeds contain, you can add real fact-checks that you pick yourself. Open a CSV with the columns
`claim,rating,url,source,date,headline,language` and add one row per fact-check you have read on the fact-checker's own site
(claim as they state it, their rating, the link, the date). Every field except `headline` and `language` is required; the
loader rejects a bad rating, link or date instead of guessing.

```bash
python scripts/add_factchecks.py my_factchecks.csv            # validate only
python scripts/add_factchecks.py my_factchecks.csv --apply    # store, tagged "curated-by-hand"
```

Only enter genuine published fact-checks; a made-up entry would make the demo a fabrication.

## 5. Freeze before presenting

* Run steps 2-4 the day before, then restart the API and check your demo claims once.
* Do not start `docker compose` services named `ingester`, and do not run `rag.ingester`, `rag.backfill` or `refresh_kb.py`
  on the day: they write to the KB and use the network and the Groq quota.
* `GROQ_API_KEY` unset or unreachable is safe: the scorer falls back to similarity (see `RAG_FALLBACK_MIN_SIM`).

## What this does not fix

A brand-new claim with no fact-check anywhere still comes back "No matching fact-check found". That is the correct answer for
a system that matches against published fact-checks; it is not evidence that the claim is true.
