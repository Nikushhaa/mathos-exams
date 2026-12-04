// Achievements + level overview.

import { call } from "../bridge.js";
import { h } from "../dom.js";
import { icon } from "../icons.js";

export async function achievementsView(root) {
  const [list, profile] = await Promise.all([call("get_achievements"), call("get_profile")]);
  const lv = profile.level;
  const fill = h("i");
  fill.style.width = `${Math.round(lv.progress * 100)}%`;

  root.append(
    h("div.page-head", h("div",
      h("h1", "მიღწევები"),
      h("p", "მიღწევები ნამდვილ შედეგებზეა მიბმული — ამოხსნილ ამოცანებზე, სიზუსტესა და რეგულარულ მეცადინეობაზე."),
    )),
    h("div.panel.level-panel",
      h("div", h("div.stat-value", `დონე ${lv.level}`), h("div.stat-label", `${lv.xp} XP სულ`)),
      h("div.level-track", h("span.meter.wide.is-mid", fill),
        h("div.row-sub", `შემდეგ დონემდე: ${lv.next_level_at - lv.xp} XP`)),
    ),
    h("div.grid-2", { style: "margin-top:16px" }, list.map((a) => {
      const bar = h("i");
      bar.style.width = `${Math.round(a.progress * 100)}%`;
      return h("div.panel.ach", { class: a.unlocked_at ? "is-unlocked" : "" },
        h("div.ach-icon", icon(a.icon)),
        h("div.ach-body",
          h("h3", a.name_ka),
          h("p", a.description_ka),
          a.unlocked_at
            ? h("span.chip.is-amber", `მიღებულია ${a.unlocked_at.slice(0, 10)}`)
            : h("span.meter.is-mid", bar)));
    })),
  );
}
