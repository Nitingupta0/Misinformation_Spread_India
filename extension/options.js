import { DEFAULT_SETTINGS, normaliseBaseUrl, testConnection } from "./lib/api.js";

const $ = id => document.getElementById(id);
const status = msg => { $("status").textContent = msg; };

chrome.storage.sync.get(DEFAULT_SETTINGS).then(s => {
  $("apiBase").value = s.apiBase;
  $("apiKey").value = s.apiKey;
});

$("save").addEventListener("click", async () => {
  const apiBase = normaliseBaseUrl($("apiBase").value);
  if (!apiBase) return status("Enter a valid address, e.g. http://localhost:8000");

  // Hosts other than localhost need an explicit grant; this click is the user gesture.
  const origin = new URL(apiBase).origin + "/*";
  const granted = await chrome.permissions.contains({ origins: [origin] });
  if (!granted && !(await chrome.permissions.request({ origins: [origin] }))) {
    return status("Permission to contact that address was declined.");
  }
  await chrome.storage.sync.set({ apiBase, apiKey: $("apiKey").value.trim() });
  status("Saved.");
});

// Tests whatever is currently typed in the form (saved or not).
$("test").addEventListener("click", async () => {
  status("Testing…");
  const result = await testConnection({ apiBase: $("apiBase").value, apiKey: $("apiKey").value.trim() });
  status(result.message);
});
