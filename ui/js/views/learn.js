// Curriculum tree and topic pages.

import { call } from "../bridge.js";
import { h, meter, weightDots } from "../dom.js";
import { mathEl } from "../math.js";

export async function learnView(root) {
  const tree = await call("get_curriculum");
  root.append(
    h("div.page-head", h("div",
      h("h1", "სასწავლო პროგრამა"),
      h("p", "სასკოლო მათემატიკის სრული რუკა. წერტილები აჩვენებს, რამდენად ხშირად გვხვდება თემა ეროვნულ გამოცდაზე."),
    )),
    ...tree.map((cat) => h("section.cat-block",
      h("div.cat-head", h("h2", cat.name_ka), h("span", `${cat.topics.length} თემა`)),
      h("div.grid-3", cat.topics.map((t) =>
        h("a.topic-tile", { href: `#/learn/${t.id}` },
          h("h3", t.name_ka),
          h("p", t.summary_ka),
          h("div.tile-foot", weightDots(t.exam_weight),
            t.formula_count ? h("span", `${t.formula_count} ფორმულა`) : null,
            t.attempts ? h("span.tile-mastery", meter(t.mastery), `${Math.round(t.mastery * 100)}%`) : null),
        ))),
    )),
  );
}

export async function topicView(root, { params }) {
  const topic = await call("get_topic", params.id);
  call("log_view", "topic", topic.id).catch(() => {});

  root.append(
    h("div.crumbs", h("a", { href: "#/learn" }, "სასწავლო პროგრამა"), " / ", topic.category.name_ka),
    h("div.page-head", h("div",
      h("h1", topic.name_ka),
      h("p", topic.summary_ka),
    ), h("div.actions", weightDots(topic.exam_weight),
      topic.has_practice ? h("a.btn.btn-primary", { href: `#/practice?topic=${topic.id}` }, "ივარჯიშე") : null)),

    h("div.grid-2",
      h("div.panel",
        h("div.panel-title", "ფორმულები"),
        topic.formula_cards.length
          ? h("div.row-list", topic.formula_cards.map((f) =>
              h("a.row", { href: `#/formulas/${f.id}` },
                h("div.row-main", h("div.row-title", f.name_ka)),
                h("div.row-end", mathEl(f.latex)))))
          : h("p", { style: "color:var(--c-muted);font-size:14px" },
              "ამ თემის ფორმულის ბარათები ჯერ არ არის ბიბლიოთეკაში."),
      ),
      h("div.panel",
        h("div.panel-title", "ჯერ უნდა იცოდე"),
        topic.prerequisite_topics.length
          ? h("div", { style: "display:flex;gap:8px;flex-wrap:wrap" },
              topic.prerequisite_topics.map((p) => h("a.chip.chip-link", { href: `#/learn/${p.id}` }, p.name_ka)))
          : h("p", { style: "color:var(--c-muted);font-size:14px" }, "ეს საწყისი თემაა — წინასწარი ცოდნა არ სჭირდება."),
        topic.unlocks.length ? [
          h("div.panel-title", { style: "margin-top:20px" }, "შემდეგ შეგიძლია ისწავლო"),
          h("div", { style: "display:flex;gap:8px;flex-wrap:wrap" },
            topic.unlocks.map((p) => h("a.chip.chip-link", { href: `#/learn/${p.id}` }, p.name_ka))),
        ] : null,
      ),
    ),
    topic.has_practice
      ? h("a.panel.practice-cta", { href: `#/practice?topic=${topic.id}`, style: "margin-top:16px" },
          h("div", h("div.panel-title", "ივარჯიშე ამ თემაზე"),
            h("p", `${topic.generator_count} ტიპის ამოცანა, სირთულე 1–6: მინიშნებები სამ საფეხურად და ნაბიჯ-ნაბიჯ ამოხსნა.`)),
          h("span.btn.btn-primary", "დაწყება"))
      : h("div.panel.panel-quiet", { style: "margin-top:16px" },
          h("p", { style: "color:var(--c-chalk-2);font-size:14px" },
            "ამ თემისთვის ამოცანების გენერატორი ჯერ არ არის — ის მომდევნო განახლებებში დაემატება. მანამდე ივარჯიშე მონათესავე თემებზე.")),
  );
}
