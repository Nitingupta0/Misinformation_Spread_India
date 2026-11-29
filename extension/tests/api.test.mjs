// Run with: node --test extension/tests/*.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import {
  buildCheckRequest, checkClaim, cleanClaim, describeFailure, normaliseBaseUrl, validateClaim, verdictView,
} from "../lib/api.js";

const settings = { apiBase: "http://localhost:8000/", apiKey: "k" };

test("normaliseBaseUrl accepts http(s) and trims trailing slashes", () => {
  assert.equal(normaliseBaseUrl("http://localhost:8000/"), "http://localhost:8000");
  assert.equal(normaliseBaseUrl("example.com/api//"), "https://example.com/api");
  assert.equal(normaliseBaseUrl("  https://a.b  "), "https://a.b");
});

test("normaliseBaseUrl rejects junk and non-http schemes", () => {
  for (const bad of ["", "   ", null, undefined, "javascript:alert(1)", "ftp://x.y", "http://"]) {
    assert.equal(normaliseBaseUrl(bad), null, String(bad));
  }
});

test("cleanClaim collapses whitespace and clamps length", () => {
  assert.equal(cleanClaim("  a \n\t b  "), "a b");
  assert.equal(cleanClaim("x".repeat(6000)).length, 5000);
});

test("validateClaim enforces the minimum length", () => {
  assert.equal(validateClaim("short").ok, false);
  const ok = validateClaim("this is a long enough claim");
  assert.equal(ok.ok, true);
});

test("buildCheckRequest targets /v1/check with key and optional page url", () => {
  const { url, init } = buildCheckRequest(settings, "some claim text here", "https://news.example/a");
  assert.equal(url, "http://localhost:8000/v1/check");
  assert.equal(init.headers["X-API-Key"], "k");
  assert.deepEqual(JSON.parse(init.body), { text: "some claim text here", url: "https://news.example/a" });
});

test("buildCheckRequest omits non-http page urls and rejects a bad base", () => {
  const { init } = buildCheckRequest(settings, "some claim text here", "chrome://extensions");
  assert.equal("url" in JSON.parse(init.body), false);
  assert.throws(() => buildCheckRequest({ apiBase: "nope:" }, "some claim text here"));
});

test("describeFailure gives actionable messages", () => {
  assert.match(describeFailure(401), /API key/);
  assert.match(describeFailure(429), /Rate limit/);
  assert.match(describeFailure(503), /server/);
  assert.equal(describeFailure(400, "bad input"), "bad input");
});

test("checkClaim returns JSON on success", async () => {
  const fetchImpl = async () => ({ ok: true, json: async () => ({ label: "FAKE", confidence: 0.9 }) });
  assert.deepEqual(await checkClaim(settings, "some claim text here", null, fetchImpl), { label: "FAKE", confidence: 0.9 });
});

test("checkClaim maps HTTP and network failures to readable errors", async () => {
  const unauthorized = async () => ({ ok: false, status: 401, json: async () => ({ detail: "x" }) });
  await assert.rejects(checkClaim(settings, "some claim text here", null, unauthorized), /API key/);
  const down = async () => { throw new TypeError("fetch failed"); };
  await assert.rejects(checkClaim(settings, "some claim text here", null, down), /Could not reach/);
});

test("verdictView maps labels, confidence and fact-check links", () => {
  const v = verdictView({
    label: "FAKE", confidence: 0.876, explanation: "e", coverage_warning: "w", cib_detected: true,
    fact_check_url: "https://x.y/z", fact_check_title: "T",
  });
  assert.deepEqual(v, {
    label: "Likely false", tone: "bad", confidencePct: 88, explanation: "e", warning: "w",
    coordinated: true, factCheck: { url: "https://x.y/z", title: "T" },
  });
  assert.equal(verdictView({ label: "???" }).tone, "neutral");
  assert.equal(verdictView({ label: "REAL" }).factCheck, null);
});
