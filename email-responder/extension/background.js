const API_URL = "http://localhost:8000/suggest-reply";

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.type !== "SUGGEST") return;
  fetch(API_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email_text: msg.email_text, tone: msg.tone })
  })
    .then(async (r) => {
      if (!r.ok) throw new Error("API returned HTTP " + r.status);
      return r.json();
    })
    .then((d) => sendResponse({ ok: true, reply: d.suggested_reply }))
    .catch((e) => sendResponse({ ok: false, error: String(e) }));
  return true; // async response
});
