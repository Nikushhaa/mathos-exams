// Bridge to the Python Api.
// Desktop: window.pywebview.api.<name>(...)   Dev and website: POST /api/<name> {args}
// On the website (mathos.web) a 401 means the session ended — go to the sign-in page.
// Both resolve to the same envelope {ok, data} | {ok:false, error:{code, message_ka}}.

let modePromise = null;
let unloading = false;
window.addEventListener("beforeunload", () => { unloading = true; });
window.addEventListener("pagehide", () => { unloading = true; });

/** True while the page is being replaced (reload, subject switch) — aborted requests are expected then. */
export const isUnloading = () => unloading;

function detectMode() {
  if (modePromise) return modePromise;
  modePromise = new Promise((resolve) => {
    let settled = false;
    const done = (mode) => { if (!settled) { settled = true; resolve(mode); } };

    if (window.pywebview && window.pywebview.api) done("native");
    window.addEventListener("pywebviewready", () => done("native"), { once: true });

    // Dev bridge probe: only the MathOS dev server answers POST /api/app_info.
    fetch("/api/app_info", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{\"args\":[]}" })
      .then((r) => { if (r.status === 401) { toLogin(); return null; } return r.ok ? r.json() : null; })
      .then((j) => { if (j && typeof j.ok === "boolean") done("http"); })
      .catch(() => {});

    setTimeout(() => done(window.pywebview && window.pywebview.api ? "native" : "offline"), 8000);
  });
  return modePromise;
}

function toLogin() {
  if (!unloading) { unloading = true; location.replace("/login"); }
}

export class ApiError extends Error {
  constructor(code, messageKa) { super(messageKa); this.code = code; this.messageKa = messageKa; }
}

async function raw(name, args) {
  const mode = await detectMode();
  if (mode === "native") return window.pywebview.api[name](...args);
  if (mode === "http") {
    let res;
    try {
      res = await fetch(`/api/${name}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ args }),
      });
    } catch (err) {
      if (unloading) return new Promise(() => {}); // page is reloading — drop the request quietly
      throw new ApiError("network", "აპლიკაციის ძრავთან კავშირი გაწყდა.");
    }
    if (res.status === 401) { toLogin(); return new Promise(() => {}); }
    if (!res.ok) {
      const j = await res.json().catch(() => null);           // the website explains its refusals (too large, …)
      if (j && j.error) return j;
      throw new ApiError("http_" + res.status, "სერვერთან კავშირი ვერ დამყარდა.");
    }
    try {
      return await res.json();
    } catch (err) {
      if (unloading) return new Promise(() => {}); // the reload cut the response off
      throw new ApiError("network", "აპლიკაციის ძრავთან კავშირი გაწყდა.");
    }
  }
  throw new ApiError("offline", "აპლიკაციის ძრავი არ პასუხობს. გადატვირთე პროგრამა.");
}

/** Call an Api endpoint; returns `data` or throws ApiError. */
export async function call(name, ...args) {
  const envelope = await raw(name, args);
  if (!envelope || envelope.ok !== true) {
    const err = (envelope && envelope.error) || {};
    throw new ApiError(err.code || "unknown", err.message_ka || "დაფიქსირდა შეცდომა.");
  }
  return envelope.data;
}

export function reportError(message, source = "") {
  raw("log_client_error", [String(message), source]).catch(() => {});
}
