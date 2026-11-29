"""Reproduce the three headline findings from output_merged.md in one run.

Usage:  python om_repro.py [base_url] [api_key]
Live demo: python om_repro.py http://localhost:8001 demo_self@2026
"""
import json
import os
import sys
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NS_BASE", "http://localhost:8001")
KEY = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("NS_KEY", "")
H = {"X-API-Key": KEY, "Content-Type": "application/json"}


def call(method, path, payload=None, headers=H):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.status, json.loads(r.read().decode("utf-8", "replace"))


# (a) C-1 / H-2: ordinary English is classified as Hinglish, and a degenerate
#     string is labelled FAKE at a hardcoded 0.7 citing an unrelated Telugu fact-check.
for label, text in [
    ("plain English ", "The main reason to check this claim is that the source is unknown to us."),
    ("all-a string  ", "a" * 200),
]:
    st, b = call("POST", "/v1/check", {"text": text})
    print(f"[{label}] HTTP {st}  language={b.get('language')!r}  label={b.get('label')}  "
          f"confidence={b.get('confidence')}  fact_check_source={b.get('fact_check_source')!r}")
    print(f"                 explanation: {str(b.get('explanation'))[:150]}")

# (c) H-4: the statistics endpoint answers with no credential at all.
st, b = call("GET", "/v1/stats", headers={"Content-Type": "application/json"})
print(f"[/v1/stats    ] HTTP {st} with NO API key -> thresholds={b.get('thresholds')} "
      f"kb_fact_check_count={b.get('kb_fact_check_count')} orgs={b.get('fact_checker_orgs')}")
