// Settings: profile, learning preferences, data (export / import / reset), about.

import { call } from "../bridge.js";
import { h, toast } from "../dom.js";
import { t } from "../i18n.js";
import { applySettings } from "../app-state.js";

const DIFFICULTIES = [
  [1, "1 — ძალიან მარტივი"], [2, "2 — მარტივი"], [3, "3 — საშუალო"],
  [4, "4 — რთული"], [5, "5 — ძალიან რთული"], [6, "6 — ეროვნული გამოცდის გამოწვევა"],
];

const PHASES = [
  "არქიტექტურა და საფუძველი", "მონაცემთა ბაზა და პროფილი", "მთავარი პანელი",
  "ფორმულების ბიბლიოთეკა და ძიება", "ამოცანების გენერატორი", "ნაბიჯ-ნაბიჯ ამოხსნები",
  "პროგრესი და სტატისტიკა", "შეცდომების რვეული", "დღის დავალება და რეკომენდაციები",
  "ეროვნული გამოცდის სიმულაცია", "დახვეწა და ანიმაციები", "ტესტირება და ინსტალერი",
];

export async function settingsView(root, { router, onProfileChanged }) {
  const [s, profile, info, backups, subjects, ai] = await Promise.all([
    call("get_settings"), call("get_profile"), call("app_info"), call("list_backups"), call("list_subjects"),
    call("ai_status")]);
  const web = info.web || null;                              // the website (mathos.web): account instead of local files
  const aiPanel = h("div.panel#ai-settings");
  const renderAi = (st) => {
    if (st.web) {
      aiPanel.replaceChildren(h("div.panel-title", "AI-შეფასება"),
        h("p.prose", st.configured ? "თხზულებისა და ღია დავალებების AI-შეფასება საიტზე ჩართულია — ღილაკი „AI-შეფასება“ პასუხის შემოწმების შემდეგ გამოჩნდება."
          : "AI-შეფასება საიტზე ჯერ ჩართული არ არის. შეგიძლია ნიმუშს შეადარო და თვითონ შეაფასო."));
      return;
    }
    const key = h("input.input#ai-key", { type: "password", autocomplete: "off", placeholder: "sk-ant-…" });
    const model = h("select.select#ai-model", st.models.map((m) => h("option", { value: m, selected: m === st.model ? true : null }, m)));
    aiPanel.replaceChildren(
      h("div.panel-title", "AI-შეფასება (სურვილისამებრ, თხზულებისთვის)"),
      h("p.prose", "თხზულების AI-შეფასება იყენებს შენს Anthropic API გასაღებს და ინტერნეტს. ტექსტი იგზავნება მხოლოდ მაშინ, ",
        "როცა თხზულებაზე თვითონ დააჭერ „AI-შეფასებას“. გასაღები ინახება მხოლოდ ამ კომპიუტერში, ცალკე ფაილში ",
        "(ასლებში და ექსპორტში არ ხვდება). მოთხოვნის ღირებულება შენს Anthropic ანგარიშზე აისახება."),
      st.configured ? h("p.prose", { style: "margin-top:8px" }, "შენახული გასაღები: ", h("code", st.masked), " · მოდელი: ", h("code", st.model)) : null,
      h("div.settings-grid", { style: "margin-top:12px" },
        h("div.field", h("label", { for: "ai-key" }, st.configured ? "ახალი გასაღები" : "API გასაღები"), key),
        h("div.field", h("label", { for: "ai-model" }, "მოდელი"), model)),
      h("div.form-actions",
        h("button.btn.btn-primary", { type: "button", onclick: async () => {
          try { renderAi(await call("ai_save_key", key.value, model.value)); toast("გასაღები შენახულია."); }
          catch (err) { toast(err.messageKa || "ვერ შეინახა.", 4000); }
        } }, "შენახვა"),
        st.configured ? h("button.btn", { type: "button", onclick: async () => {
          renderAi(await call("ai_clear_key")); toast("გასაღები წაიშალა.");
        } }, "გასაღების წაშლა") : null));
  };
  renderAi(ai);
  const currentSubject = subjects.subjects.find((x) => x.id === subjects.current);
  const askSubject = h("input#ask-subject-setting", { type: "checkbox", checked: s.ask_subject_on_start });
  askSubject.addEventListener("change", async () => {
    await call("save_settings", { ask_subject_on_start: askSubject.checked });
    toast(askSubject.checked ? "გახსნისას საგანს გკითხავ" : "გაიხსნება ბოლოს არჩეული საგანი");
  });

  // ---------------------------------------------------------------- profile
  const name = h("input.input#pname", { value: profile.name, maxlength: 40 });
  const goal = h("input.input#goal", { type: "number", min: 1, max: 100, value: profile.daily_goal });
  const saveProfile = async () => {
    try {
      await call("update_profile", { name: name.value, daily_goal: Number(goal.value) });
      onProfileChanged?.();
      toast("პროფილი შენახულია");
    } catch (err) { toast(err.messageKa); }
  };

  // ------------------------------------------------------------ preferences
  const diff = h("select.select#difficulty",
    DIFFICULTIES.map(([v, label]) => h("option", { value: v, selected: v === s.preferred_difficulty }, label)));
  const anim = h("input", { type: "checkbox", checked: s.animations });
  const sound = h("input", { type: "checkbox", checked: s.sound });
  const savePrefs = async () => {
    try {
      const saved = await call("save_settings", {
        preferred_difficulty: Number(diff.value), animations: anim.checked, sound: sound.checked });
      applySettings(saved);
      toast(t("settings.saved"));
    } catch (err) { toast(err.messageKa); }
  };

  // ------------------------------------------------------------------- data
  const exportBtn = h("button.btn", { onclick: async () => {
    try {
      const r = await call("export_progress");
      if (r && r.text) {                                      // website: the browser downloads the file
        const url = URL.createObjectURL(new Blob([r.text], { type: "application/json" }));
        const a = h("a", { href: url, download: r.filename });
        document.body.append(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 5000);
        toast(`ფაილი ჩამოიტვირთა: ${r.filename}`, 5000);
      } else if (r) toast(`შენახულია: ${r.path}`, 6000);
    } catch (err) { toast(err.messageKa); }
  } }, "პროგრესის ექსპორტი");

  const fileInput = h("input", { type: "file", accept: ".json,application/json", hidden: true,
    onchange: async () => {
      const file = fileInput.files[0];
      fileInput.value = "";
      if (!file) return;
      if (!confirm("აღდგენა ჩაანაცვლებს მიმდინარე პროგრესს ფაილში შენახულით. მიმდინარე მონაცემების ასლი ავტომატურად შეინახება. გავაგრძელოთ?")) return;
      try {
        const text = await file.text();
        await call("import_progress", text);
        toast("პროგრესი აღდგენილია");
        onProfileChanged?.(true);
      } catch (err) { toast(err.messageKa, 6000); }
    } });
  const importBtn = h("button.btn", { onclick: () => fileInput.click() }, "აღდგენა ფაილიდან");

  const confirmInput = h("input.input#confirm-reset", { placeholder: "ჩაწერე: წაშლა", autocomplete: "off" });
  const resetBtn = h("button.btn.btn-danger", { onclick: async () => {
    try {
      await call("reset_progress", confirmInput.value);
      toast("პროგრესი წაიშალა. ასლი შენახულია სარეზერვო საქაღალდეში.", 6000);
      onProfileChanged?.(true);
    } catch (err) { toast(err.messageKa); }
  } }, "პროგრესის წაშლა");

  root.append(
    h("div.page-head", h("div", h("h1", t("nav.settings")))),
    web ? accountPanel(web) : null,

    h("div.panel",
      h("div.panel-title", "პროფილი"),
      h("div.settings-grid",
        h("div.field", h("label", { for: "pname" }, "სახელი"), name),
        h("div.field", h("label", { for: "goal" }, "დღის მიზანი (ამოცანა)"), goal,
          h("span.hint", "რამდენი ამოცანის ამოხსნა გინდა ყოველდღე. 1-დან 100-მდე.")),
      ),
      h("div.form-actions", h("button.btn.btn-primary", { onclick: saveProfile }, "შენახვა")),
    ),

    h("div.panel",
      h("div.panel-title", "საგანი"),
      h("p.prose", "ახლა გახსნილია: ", h("strong", currentSubject ? currentSubject.name_ka : "მათემატიკა"), ". ",
        "პროფილი, დონე, სერია და პარამეტრები ყველა საგანს აქვს საერთო."),
      h("div.settings-grid", { style: "margin-top:12px" },
        h("div.field", h("label.switch", askSubject, "გახსნისას მკითხე, რომელი საგანი გავხსნა"),
          h("span.hint", "თუ გამორთავ, ავტომატურად გაიხსნება ბოლოს არჩეული საგანი."))),
      h("div.form-actions", h("button.btn", { onclick: () => { location.href = `${location.pathname}?choose=1`; } }, "საგნის შეცვლა"))),

    h("div.panel",
      h("div.panel-title", "სწავლის პარამეტრები"),
      h("div.settings-grid",
        h("div.field", h("label", { for: "difficulty" }, "სასურველი სირთულე"), diff,
          h("span.hint", "ვარჯიშის საწყისი სირთულე; შემდეგ აპლიკაცია შენს შედეგებს მოერგება.")),
        h("div.field", h("label", "ენა"), h("select.select", { disabled: true }, h("option", "ქართული")),
          h("span.hint", "ინტერფეისი ქართულ ენაზეა.")),
        h("label.switch", anim, "ანიმაციები"),
        h("div.field", h("label.switch", sound, "ხმოვანი ეფექტები"),
          h("span.hint", "ხმები ვარჯიშის რეჟიმთან ერთად ჩაირთვება.")),
      ),
      h("div.form-actions", h("button.btn.btn-primary", { onclick: savePrefs }, "შენახვა")),
    ),

    ...(["georgian", "english"].includes(subjects.current) ? [aiPanel] : []),

    h("div.panel",
      h("div.panel-title", "მონაცემები"),
      h("p.prose", web
        ? "პროგრესი შენს ანგარიშზე ინახება — ნებისმიერი კომპიუტერიდან შესვლისას იგივე დაგხვდება. ექსპორტით შეგიძლია ფაილი "
          + "შენთანაც შეინახო; ის MathOS-ის კომპიუტერის აპშიც აღდგება."
        : "მთელი პროგრესი შენს კომპიუტერში ინახება. აპლიკაცია ყოველდღე ავტომატურად ქმნის ასლს " +
          "(ბოლო 14 დღე). ექსპორტით შეგიძლია ფაილი სხვაგანაც შეინახო და მოგვიანებით აღადგინო."),
      h("div.form-actions", exportBtn, importBtn, fileInput),
      h("div.danger-zone",
        h("div.field", h("label", { for: "confirm-reset" }, "ყველა პროგრესის წაშლა"),
          h("span.hint", "წაშლამდე ავტომატურად შეინახება ასლი. დასადასტურებლად ჩაწერე სიტყვა «წაშლა»."),
          h("div.inline", confirmInput, resetBtn))),
      backups.length
        ? h("details.backups", h("summary", `ავტომატური ასლები (${backups.length})`),
            h("ul", backups.map((b) => h("li", `${b.name} — ${Math.max(1, Math.round(b.size / 1024))} KB`))),
            h("p.hint", info.data_dir))
        : null,
    ),

    h("div.panel",
      h("div.panel-title", "აპლიკაციის შესახებ"),
      h("p.prose", `MathOS ${info.version} · ${info.content.topics} თემა · ${info.content.formulas} ფორმულის ბარათი`),
      web ? null : h("div.notice", { style: "margin-top:12px" }, h("div",
        h("strong", "განახლება: "),
        "ახალი ვერსიის zip გადმოწერე „Downloads“-ში, დახურე MathOS და პროგრამის საქაღალდეში ორჯერ დააჭირე ",
        h("code", "update.bat"), "-ს (ან zip-ი პირდაპირ გადაათრიე მასზე). ის თავად გახსნის, ჩაანაცვლებს და ააწყობს ახალ ვერსიას. ",
        "შენი პროგრესი უცვლელი რჩება.")),
      info.phase >= PHASES.length ? h("p.hint", { style: "margin-top:12px" }, "ყველა ეტაპი დასრულებულია — ეს არის სრული ვერსია 1.0.") : null,
      h("ol.roadmap", { style: "margin-top:12px" }, PHASES.map((nameKa, i) => {
        const n = i + 1;
        const cls = n <= info.phase ? "is-done" : n === info.phase + 1 ? "is-current" : "";
        return h("li", { class: cls }, nameKa,
          n <= info.phase ? h("span.chip", "მზადაა") : n === info.phase + 1 ? h("span.chip.is-amber", "შემდეგი") : h("span"));
      })),
    ),
  );
}

// ---------------------------------------------------------------- website account (mathos.web)
async function authPost(action, body) {
  const res = await fetch(`/auth/${action}`, { method: "POST", headers: { "Content-Type": "application/json" },
    credentials: "same-origin", body: JSON.stringify(body || {}) });
  const j = await res.json().catch(() => null);
  if (!j || !j.ok) throw new Error((j && j.error && j.error.message_ka) || "ვერ მოხერხდა.");
  return j.data;
}

function accountPanel(web) {
  const old = h("input.input#pw-old", { type: "password", autocomplete: "current-password" });
  const nw = h("input.input#pw-new", { type: "password", autocomplete: "new-password", minlength: 8 });
  const plan = web.plan === "paid"
    ? h("span.chip.is-good", web.plan_until ? `PAID — ${web.plan_until}-მდე` : "PAID")
    : h("span.chip", "FREE");
  return h("div.panel#account",
    h("div.panel-title", "ანგარიში"),
    h("p.prose", h("strong", web.email), " · ვერსია: ", plan),
    h("details", { style: "margin-top:12px" }, h("summary", "პაროლის შეცვლა"),
      h("div.settings-grid", { style: "margin-top:12px" },
        h("div.field", h("label", { for: "pw-old" }, "ამჟამინდელი პაროლი"), old),
        h("div.field", h("label", { for: "pw-new" }, "ახალი პაროლი"), nw, h("span.hint", "მინიმუმ 8 სიმბოლო. სხვა მოწყობილობებზე სესია დასრულდება."))),
      h("div.form-actions", h("button.btn.btn-primary", { type: "button", onclick: async () => {
        try { await authPost("password", { old: old.value, new: nw.value }); old.value = nw.value = ""; toast("პაროლი შეიცვალა."); }
        catch (err) { toast(err.message, 4000); }
      } }, "შეცვლა"))),
    h("div.form-actions", h("button.btn#logout", { type: "button", onclick: async () => {
      try { await authPost("logout"); } finally { location.replace("/login"); }
    } }, "გასვლა")));
}
