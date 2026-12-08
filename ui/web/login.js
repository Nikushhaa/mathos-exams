// Sign in / register for the website (mathos.web). On success the server sets an HttpOnly session cookie and the app opens.

const form = document.getElementById("auth-form");
const email = document.getElementById("email");
const pw = document.getElementById("password");
const pw2 = document.getElementById("password2");
const repeat = document.getElementById("repeat-field");
const hint = document.getElementById("pw-hint");
const errorBox = document.getElementById("auth-error");
const submit = document.getElementById("auth-submit");
const title = document.getElementById("auth-title");
let mode = new URLSearchParams(location.search).get("mode") === "register" ? "register" : "login";

function setMode(m) {
  mode = m;
  for (const b of document.querySelectorAll(".auth-tabs [data-mode]")) b.setAttribute("aria-selected", String(b.dataset.mode === m));
  repeat.hidden = m !== "register";
  hint.hidden = m !== "register";
  pw.autocomplete = m === "register" ? "new-password" : "current-password";
  submit.textContent = m === "register" ? "ანგარიშის შექმნა" : "შესვლა";
  title.textContent = m === "register" ? "რეგისტრაცია" : "შესვლა";
  showError("");
}

function showError(text) {
  errorBox.textContent = text;
  errorBox.hidden = !text;
}

for (const b of document.querySelectorAll(".auth-tabs [data-mode]")) b.addEventListener("click", () => setMode(b.dataset.mode));

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  showError("");
  if (!email.value.trim() || !pw.value) { showError("შეავსე ელფოსტა და პაროლი."); return; }
  if (mode === "register") {
    if (pw.value.length < 8) { showError("პაროლი მინიმუმ 8 სიმბოლო უნდა იყოს."); return; }
    if (pw.value !== pw2.value) { showError("პაროლები ერთმანეთს არ ემთხვევა."); return; }
  }
  submit.disabled = true;
  try {
    const res = await fetch(`/auth/${mode}`, {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "same-origin",
      body: JSON.stringify({ email: email.value, password: pw.value }),
    });
    const j = await res.json().catch(() => null);
    if (j && j.ok) { location.replace("/"); return; }
    showError((j && j.error && j.error.message_ka) || "ვერ მოხერხდა. სცადე თავიდან.");
  } catch (err) {
    showError("სერვერთან კავშირი ვერ დამყარდა.");
  } finally {
    submit.disabled = false;
  }
});

setMode(mode);
email.focus();
