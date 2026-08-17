// Pure client of the /v1/* API. No business logic here.
const API_KEY = "demo-key-2026";

async function apiGet(path, params) {
  const url = new URL(path, window.location.origin);
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") url.searchParams.set(k, v);
    });
  }
  try {
    const r = await fetch(url, { headers: { "X-API-Key": API_KEY } });
    if (!r.ok) return null;
    return await r.json();
  } catch {
    return null;
  }
}

async function apiPost(path, body, params) {
  const url = new URL(path, window.location.origin);
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") url.searchParams.set(k, v);
    });
  }
  try {
    const r = await fetch(url, {
      method: "POST",
      headers: { "X-API-Key": API_KEY, "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!r.ok) {
      const detail = await r.json().catch(() => null);
      return { error: detail?.detail || "Something went wrong." };
    }
    return { data: await r.json() };
  } catch {
    return { error: "Could not reach the server. Is the API running?" };
  }
}

export const LANG_NAMES = {
  en: "English", hi: "Hindi", "hi-Latn": "Hinglish", bn: "Bengali",
  ta: "Tamil", te: "Telugu", mr: "Marathi", gu: "Gujarati", pa: "Punjabi",
};

export { apiGet, apiPost };
