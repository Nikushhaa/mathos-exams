import { isUnloading } from "./bridge.js";

// Hash router: "#/formulas/triangle-area?x=1" → route "/formulas/:id", params {id}, query {x}

export class Router {
  constructor(outlet, { onNavigate, context = {}, home = "/home" } = {}) {
    this.home = home;
    this.outlet = outlet;
    this.context = context;
    this.routes = [];
    this.onNavigate = onNavigate;
    this.current = null;
    window.addEventListener("hashchange", () => this.resolve());
  }

  add(pattern, view) {
    const keys = [];
    const regex = new RegExp("^" + pattern.replace(/:([a-z_]+)/gi, (_, k) => { keys.push(k); return "([^/]+)"; }) + "$");
    this.routes.push({ pattern, regex, keys, view });
    return this;
  }

  go(path) {
    if (location.hash === "#" + path) this.resolve();
    else location.hash = path;
  }

  async resolve() {
    const hash = location.hash.slice(1) || this.home;
    const [pathPart, queryString = ""] = hash.split("?");
    const [path, anchor = ""] = pathPart.split("#");          // "#/en/program#grammar" → section anchor
    const query = Object.fromEntries(new URLSearchParams(queryString));
    const match = this.routes.map((r) => ({ r, m: path.match(r.regex) })).find((x) => x.m);
    if (!match) { this.go(this.home); return; }

    const params = {};
    match.r.keys.forEach((k, i) => { params[k] = decodeURIComponent(match.m[i + 1]); });

    const token = Symbol("nav");
    this.current = token;
    const container = document.createElement("section");
    container.className = "view is-entering";
    try {
      await match.r.view(container, { ...this.context, params, query, router: this });
    } catch (err) {
      if (isUnloading()) return;               // the page is being replaced — nothing to show
      console.error(err);
      container.replaceChildren(errorView(err));
    }
    if (this.current !== token) return; // a newer navigation won the race
    this.outlet.replaceChildren(container);
    this.outlet.scrollTop = 0;
    if (anchor) container.querySelector(`#${CSS.escape(anchor)}`)?.scrollIntoView({ block: "start" });
    this.onNavigate?.(match.r.pattern, path);
  }
}

function errorView(err) {
  const box = document.createElement("div");
  box.className = "notice is-error";
  box.textContent = err?.messageKa || "გვერდის ჩატვირთვა ვერ მოხერხდა.";
  return box;
}
