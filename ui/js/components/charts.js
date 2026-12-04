// Small, dependency-free SVG charts.

const NS = "http://www.w3.org/2000/svg";

function svg(tag, attrs = {}) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  return el;
}

/** Progress ring. value 0..1 */
export function ring(value, { size = 120, stroke = 10, label = "", sub = "" } = {}) {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const v = Math.max(0, Math.min(1, value || 0));
  const root = svg("svg", { viewBox: `0 0 ${size} ${size}`, width: size, height: size, class: "ring", role: "img",
    "aria-label": `${label} ${sub}`.trim() });
  root.append(
    svg("circle", { cx: size / 2, cy: size / 2, r, fill: "none", stroke: "var(--c-line)", "stroke-width": stroke }),
    svg("circle", {
      cx: size / 2, cy: size / 2, r, fill: "none", stroke: v >= 1 ? "var(--c-right)" : "var(--c-amber)",
      "stroke-width": stroke, "stroke-linecap": "round", "stroke-dasharray": `${c * v} ${c}`,
      transform: `rotate(-90 ${size / 2} ${size / 2})`, class: "ring-value",
    }),
  );
  const t1 = svg("text", { x: "50%", y: "48%", "text-anchor": "middle", class: "ring-label" });
  t1.textContent = label;
  const t2 = svg("text", { x: "50%", y: "66%", "text-anchor": "middle", class: "ring-sub" });
  t2.textContent = sub;
  root.append(t1, t2);
  return root;
}

/** Vertical bars for a week. items: [{label, value, title}] */
export function weekBars(items, { height = 96 } = {}) {
  const max = Math.max(1, ...items.map((i) => i.value));
  const width = items.length * 36;
  const root = svg("svg", { viewBox: `0 0 ${width} ${height + 22}`, class: "week-bars", role: "img",
    "aria-label": "აქტივობა ბოლო 7 დღეში" });
  items.forEach((item, i) => {
    const h = item.value > 0 ? Math.max(4, (item.value / max) * height) : 2;
    const rect = svg("rect", { x: i * 36 + 8, y: height - h, width: 20, height: h, rx: 4,
      class: item.today ? "bar is-today" : item.value > 0 ? "bar" : "bar is-empty" });
    const title = svg("title");
    title.textContent = item.title;
    rect.append(title);
    const label = svg("text", { x: i * 36 + 18, y: height + 16, "text-anchor": "middle", class: "bar-label" });
    label.textContent = item.label;
    root.append(rect, label);
  });
  return root;
}

// ------------------------------------------------------------------ Phase 7 charts
// Hover tooltips are HTML (one per chart container); marks get generous hit areas.

function tooltipFor(host) {
  let tip = host.querySelector(".chart-tip");
  if (!tip) {
    tip = document.createElement("div");
    tip.className = "chart-tip";
    tip.hidden = true;
    host.append(tip);
  }
  return {
    show(evt, lines) {
      tip.replaceChildren(...lines.map((l, i) => {
        const row = document.createElement("div");
        if (i === 0) row.className = "chart-tip-title";
        if (Array.isArray(l)) {
          const sw = document.createElement("i");
          sw.className = "chart-tip-sw";
          sw.style.background = l[0];
          row.append(sw, document.createTextNode(l[1]));
        } else row.textContent = l;
        return row;
      }));
      tip.hidden = false;
      const box = host.getBoundingClientRect();
      const x = evt.clientX - box.left, y = evt.clientY - box.top;
      tip.style.left = `${Math.min(Math.max(8, x + 14), box.width - tip.offsetWidth - 8)}px`;
      tip.style.top = `${Math.max(4, y - tip.offsetHeight - 10)}px`;
    },
    hide() { tip.hidden = true; },
  };
}

/** Integer-friendly scale: 4 gridlines at a "nice" step (1, 2, 5 × 10ⁿ). */
function niceScale(v) {
  const raw = Math.max(1, v) / 4;
  const p = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * p).find((x) => x >= raw);
  const s = Math.max(1, step);
  return { step: s, max: s * Math.max(1, Math.ceil(v / s)) };
}

/**
 * Bars over time. series: [{key, label, color}] stacked bottom→top;
 * points: [{label, tip, values: {key: number}}].
 */
export function timeBars(points, series, { height = 180, unit = "", ariaLabel = "" } = {}) {
  const host = document.createElement("div");
  host.className = "chart";
  const n = points.length;
  const W = 480, H = height, padL = 30, padB = 22, padT = 8;
  const plotW = W - padL - 4, plotH = H - padB - padT;
  const totals = points.map((p) => series.reduce((s, sr) => s + (p.values[sr.key] || 0), 0));
  const { step, max } = niceScale(Math.max(1, ...totals));
  const slot = plotW / n, barW = Math.max(3, Math.min(28, slot * 0.68));
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "chart-svg", role: "img", "aria-label": ariaLabel });
  // recessive grid: 4 lines with labels
  for (let v = 0; v <= max; v += step) {
    const y = padT + plotH - (v / max) * plotH;
    root.append(svg("line", { x1: padL, x2: W - 4, y1: y, y2: y, class: v === 0 ? "axis-base" : "grid" }));
    const t = svg("text", { x: padL - 6, y: y + 4, "text-anchor": "end", class: "axis-label" });
    t.textContent = Number.isInteger(v) ? String(v) : v.toFixed(1);
    root.append(t);
  }
  const labelEvery = Math.ceil(n / 6);
  const tip = tooltipFor(host);
  points.forEach((p, i) => {
    const cx = padL + slot * i + slot / 2;
    let base = padT + plotH;
    const segs = series.filter((sr) => (p.values[sr.key] || 0) > 0);
    segs.forEach((sr, j) => {
      const h = (p.values[sr.key] / max) * plotH;
      const top = j === segs.length - 1;
      const gap = j > 0 ? 2 : 0;                    // 2px surface gap between stacked fills
      const hh = Math.max(1, h - gap);
      const y = base - h + 0;
      const r = top ? Math.min(4, barW / 2, hh) : 0;
      // rounded data-end only on top; square at the baseline
      const d = `M${cx - barW / 2},${base - gap} V${y + r} q0,-${r} ${r},-${r} H${cx + barW / 2 - r} q${r},0 ${r},${r} V${base - gap} Z`;
      root.append(svg("path", { d, fill: sr.color, class: "bar-seg" }));
      base -= h;
    });
    if (!totals[i]) root.append(svg("rect", { x: cx - barW / 2, y: padT + plotH - 2, width: barW, height: 2, rx: 1, class: "bar-zero" }));
    const hit = svg("rect", { x: padL + slot * i, y: padT, width: slot, height: plotH, class: "hit" });
    hit.addEventListener("mousemove", (e) => tip.show(e, [p.tip, ...series.map((sr) => [sr.color, `${sr.label}: ${p.values[sr.key] || 0}${unit}`])]));
    hit.addEventListener("mouseleave", () => tip.hide());
    root.append(hit);
    if (i % labelEvery === 0 || i === n - 1) {
      const t = svg("text", { x: cx, y: H - 6, "text-anchor": "middle", class: "axis-label" });
      t.textContent = p.label;
      root.append(t);
    }
  });
  host.prepend(root);
  return host;
}

/** GitHub-style activity heatmap; cells: [{day, week, weekday, level 0..4, attempted, minutes}] */
export function heatmap(cells, weeks, { dayNames = ["ორ", "", "ოთ", "", "პა", "", ""] } = {}) {
  const host = document.createElement("div");
  host.className = "chart heatmap";
  const size = 13, gap = 3, padL = 24, padT = 4;
  const W = padL + weeks * (size + gap), H = padT + 7 * (size + gap);
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, class: "heatmap-svg", role: "img", "aria-label": "აქტივობა ბოლო 26 კვირაში" });
  dayNames.forEach((name, i) => {
    if (!name) return;
    const t = svg("text", { x: 0, y: padT + i * (size + gap) + size - 2, class: "axis-label" });
    t.textContent = name;
    root.append(t);
  });
  const tip = tooltipFor(host);
  for (const c of cells) {
    const rect = svg("rect", { x: padL + c.week * (size + gap), y: padT + c.weekday * (size + gap), width: size, height: size,
      rx: 3, class: `hm hm-${c.level}` });
    rect.addEventListener("mousemove", (e) => tip.show(e, [c.day,
      c.attempted || c.minutes ? `${c.attempted} ამოცანა · ${c.minutes} წთ` : "აქტივობა არ ყოფილა"]));
    rect.addEventListener("mouseleave", () => tip.hide());
    root.append(rect);
  }
  host.prepend(root);
  return host;
}
