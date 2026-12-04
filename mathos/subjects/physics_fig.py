"""SVG figures for physics (stages f6–f7): graphs on a grid, circuit diagrams, a lens on the optical axis, a lever, a
mirror, force vectors. Plain SVG (no script), light "paper" background like the figures of the printed test; labels are
Unicode text (KaTeX does not run inside SVG). All functions return a complete ``<svg>`` string.
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

from mathos.subjects.geography_gen import num

INK, MUTED, GRID, BG, ACCENT, ACCENT2 = "#1f2328", "#5b6b7a", "#dde2e7", "#ffffff", "#1f5fbf", "#c2410c"
FONT = "Noto Sans Georgian, Sylfaen, sans-serif"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x: float, y: float, s: str, size: float = 13, color: str = INK, anchor: str = "middle", weight: str = "", italic: bool = False) -> str:
    extra = (f' font-weight="{weight}"' if weight else "") + (' font-style="italic"' if italic else "")
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}"{extra}>{esc(s)}</text>'


def line(x1: float, y1: float, x2: float, y2: float, color: str = INK, width: float = 1.6, dash: str = "") -> str:
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"{d}/>'


def arrow(x1: float, y1: float, x2: float, y2: float, color: str = INK, width: float = 1.8, head: float = 9) -> str:
    ang = math.atan2(y2 - y1, x2 - x1)
    a1, a2 = ang + math.radians(155), ang - math.radians(155)
    p1 = (x2 + head * math.cos(a1), y2 + head * math.sin(a1))
    p2 = (x2 + head * math.cos(a2), y2 + head * math.sin(a2))
    bx, by = x2 - head * 0.7 * math.cos(ang), y2 - head * 0.7 * math.sin(ang)
    return (line(x1, y1, bx, by, color, width)
            + f'<polygon points="{x2:.1f},{y2:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{color}"/>')


def svg(w: int, h: int, label: str, body: Iterable[str]) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}" font-family="{FONT}">'
            f'<rect width="{w}" height="{h}" fill="{BG}"/>' + "".join(body) + "</svg>")


# ----------------------------------------------------------------- graphs
class Plot:
    """A coordinate grid: ``Plot(xmax, ymax, xstep, ystep, 'x-label', 'y-label', ymin=…)``; ``P(x, y)`` maps to pixels."""

    def __init__(self, xmax: float, ymax: float, xstep: float, ystep: float, xlabel: str, ylabel: str, *, ymin: float = 0,
                 w: int = 440, h: int = 280, xticks: Sequence[float] | None = None, yticks: Sequence[float] | None = None) -> None:
        self.xmax, self.ymax, self.ymin, self.xstep, self.ystep = xmax, ymax, ymin, xstep, ystep
        self.xlabel, self.ylabel, self.w, self.h = xlabel, ylabel, w, h
        self.l, self.r, self.t, self.b = 58, w - 78, 22, h - 36
        self.xticks = list(xticks) if xticks is not None else [i * xstep for i in range(int(round(xmax / xstep)) + 1)]
        n_lo = int(round(ymin / ystep))
        self.yticks = list(yticks) if yticks is not None else [i * ystep for i in range(n_lo, int(round(ymax / ystep)) + 1)]

    def P(self, x: float, y: float) -> tuple[float, float]:
        px = self.l + (self.r - self.l) * x / self.xmax
        py = self.b - (self.b - self.t) * (y - self.ymin) / (self.ymax - self.ymin)
        return px, py

    def frame(self) -> list[str]:
        out = []
        for x in self.xticks:
            px, _ = self.P(x, 0)
            out.append(line(px, self.t, px, self.b, GRID, 1))
            out.append(text(px, self.b + 16, num(x), 11.5, MUTED))
        for y in self.yticks:
            _, py = self.P(0, y)
            out.append(line(self.l, py, self.r, py, GRID, 1))
            out.append(text(self.l - 7, py + 4, num(y), 11.5, MUTED, "end"))
        _, y0 = self.P(0, 0 if self.ymin <= 0 <= self.ymax else self.ymin)
        out.append(arrow(self.l, y0, self.r + 26, y0, INK, 1.4, 8))
        out.append(arrow(self.l, self.b, self.l, self.t - 12, INK, 1.4, 8))
        out.append(text(self.w - 6, y0 + 4.5, self.xlabel, 12.5, INK, "end"))
        out.append(text(self.l + 8, self.t - 4, self.ylabel, 12.5, INK, "start"))
        return out

    def polyline(self, pts: Sequence[tuple[float, float]], color: str = ACCENT, width: float = 2.6, dots: bool = True) -> list[str]:
        pp = [self.P(x, y) for x, y in pts]
        out = [f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pp)}" fill="none" stroke="{color}" stroke-width="{width}" '
               'stroke-linejoin="round" stroke-linecap="round"/>']
        if dots:
            out += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{color}"/>' for x, y in pp]
        return out

    def curve(self, f, x0: float, x1: float, color: str = ACCENT, n: int = 160) -> list[str]:
        pts = [(x0 + (x1 - x0) * i / n, f(x0 + (x1 - x0) * i / n)) for i in range(n + 1)]
        return self.polyline(pts, color, 2.4, dots=False)

    def svg(self, label: str, body: Iterable[str]) -> str:
        return svg(self.w, self.h, label, [*self.frame(), *body])


def graph(label: str, plot: Plot, series: Sequence[Sequence[tuple[float, float]]], names: Sequence[tuple[str, float, float]] = ()) -> str:
    body: list[str] = []
    colors = [ACCENT, ACCENT2, "#15803d"]
    for i, s in enumerate(series):
        body += plot.polyline(s, colors[i % 3])
    for name, x, y in names:
        px, py = plot.P(x, y)
        body.append(text(px + 6, py - 8, name, 13, INK, "start", "700"))
    return plot.svg(label, body)


# ----------------------------------------------------------------- circuit symbols
def resistor(cx: float, cy: float, label: str, vertical: bool = False) -> list[str]:
    w, h = (14, 40) if vertical else (40, 14)
    lx, ly = (cx + 14, cy + 4) if vertical else (cx, cy - 13)
    return [f'<rect x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" width="{w}" height="{h}" fill="{BG}" stroke="{INK}" stroke-width="1.8"/>',
            text(lx, ly, label, 12.5, INK, "start" if vertical else "middle")]


def battery(cx: float, cy: float, label: str, vertical: bool = False) -> list[str]:
    """A source: the long thin plate is +, the short thick one −; the wire gap is drawn white."""
    if vertical:
        return [f'<rect x="{cx - 14}" y="{cy - 7}" width="28" height="14" fill="{BG}"/>', line(cx - 14, cy - 5, cx + 14, cy - 5, INK, 1.8),
                line(cx - 7, cy + 5, cx + 7, cy + 5, INK, 4), text(cx - 20, cy + 4, label, 12.5, INK, "end")]
    return [f'<rect x="{cx - 7}" y="{cy - 14}" width="14" height="28" fill="{BG}"/>', line(cx - 5, cy - 14, cx - 5, cy + 14, INK, 1.8),
            line(cx + 5, cy - 7, cx + 5, cy + 7, INK, 4), text(cx, cy + 30, label, 12.5, INK)]


def meter(cx: float, cy: float, letter: str) -> list[str]:
    return [f'<circle cx="{cx}" cy="{cy}" r="12" fill="{BG}" stroke="{INK}" stroke-width="1.8"/>', text(cx, cy + 4.5, letter, 13, INK, weight="700")]


def wires(points: Sequence[tuple[float, float]]) -> str:
    return (f'<polyline points="{" ".join(f"{x},{y}" for x, y in points)}" fill="none" stroke="{INK}" stroke-width="1.8" '
            'stroke-linejoin="miter"/>')


def node(x: float, y: float) -> str:
    return f'<circle cx="{x}" cy="{y}" r="3.2" fill="{INK}"/>'


def circuit_series_parallel(r1: str, r2: str, r3: str, src: str = "") -> str:
    """R1 in series with (R2 ∥ R3), closed by a source (or by terminals A, B when src is empty)."""
    body = [wires([(60, 80), (210, 80)]), wires([(210, 45), (210, 115)]), wires([(210, 45), (330, 45), (330, 115), (210, 115)]),
            wires([(330, 80), (390, 80)]), node(210, 80), node(330, 80)]
    body += resistor(130, 80, r1) + resistor(270, 45, r2) + resistor(270, 115, r3)
    if src:
        body += [wires([(390, 80), (390, 190), (60, 190), (60, 80)])] + battery(225, 190, src)
    else:
        body += [node(60, 80), node(390, 80), text(52, 85, "A", 14, INK, "end", "700"), text(398, 85, "B", 14, INK, "start", "700")]
    return svg(440, 230 if src else 150, "ელექტრული წრედის სქემა", body)


def circuit_two_branches(r1: str, r2: str, src: str, ammeter_in: int = 2) -> str:
    """A source with two parallel resistors; the ammeter is in branch 1 or 2 (or 0 — in the common wire)."""
    body = [wires([(80, 60), (360, 60)]), wires([(130, 60), (130, 140), (360, 140)]), wires([(360, 60), (360, 220), (80, 220), (80, 60)]),
            node(130, 60), node(360, 60), node(360, 140)]
    body += resistor(245, 60, r1) + resistor(245, 140, r2) + battery(220, 220, src, False)
    if ammeter_in == 1:
        body += meter(310, 60, "A")
    elif ammeter_in == 2:
        body += meter(310, 140, "A")
    else:
        body += meter(80, 140, "A")
    return svg(440, 260, "ელექტრული წრედის სქემა", body)


def circuit_series(rs: Sequence[str], src: str, volt_on: int | None = None) -> str:
    n = len(rs)
    xs = [80 + (i + 1) * 280 / (n + 1) for i in range(n)]
    body = [wires([(60, 70), (380, 70), (380, 190), (60, 190), (60, 70)])]
    for x, r in zip(xs, rs):
        body += resistor(x, 70, r)
    if volt_on is not None:
        x = xs[volt_on]
        body += [wires([(x - 34, 70), (x - 34, 125), (x + 34, 125), (x + 34, 70)]), node(x - 34, 70), node(x + 34, 70)] + meter(x, 125, "V")
    body += battery(220, 190, src)
    return svg(440, 240, "ელექტრული წრედის სქემა", body)


# ----------------------------------------------------------------- optics, levers, vectors
def lens_figure(d_cells: int, f_cells: int, h_cells: float = 2, cell: int = 16, cm_per_cell: int = 5) -> str:
    """A converging lens; the object at d cells, its real image at f cells (inverted). Grid ticks along the axis."""
    w = 2 * 13 * cell + 60
    cx, ay = w / 2, 150
    body = [line(20, ay, w - 20, ay, MUTED, 1.2)]
    for k in range(-13, 14):
        x = cx + k * cell
        body.append(line(x, ay - 4, x, ay + 4, MUTED, 1))
    body += [arrow(cx, ay, cx, ay - 92, INK, 2, 9), arrow(cx, ay, cx, ay + 92, INK, 2, 9)]
    ox, oh = cx - d_cells * cell, h_cells * cell
    ix, ih = cx + f_cells * cell, h_cells * cell * f_cells / d_cells
    body += [arrow(ox, ay, ox, ay - oh, ACCENT, 2.6), text(ox, ay + 20, "საგანი", 11.5, ACCENT),
             arrow(ix, ay, ix, ay + ih, ACCENT2, 2.6), text(ix, ay - 10, "გამოსახულება", 11.5, ACCENT2),
             line(ox, ay - oh, ix, ay + ih, MUTED, 1.2, "5 4"),
             text(cx + 6, 40, "ლინზა", 11.5, INK, "start"), text(w - 20, 24, f"1 დანაყოფი = {cm_per_cell} სმ", 11.5, MUTED, "end")]
    return svg(int(w), 260, "შემკრები ლინზა, საგანი და მისი გამოსახულება", body)


def lever_figure(n: int, pivot: int, load_at: int, force_at: int, load: str, force: str) -> str:
    """A uniform weightless bar with n equal divisions; a pivot, a hanging load and a downward force (positions 0…n)."""
    x0, x1, y = 40, 400, 110
    step = (x1 - x0) / n
    X = lambda k: x0 + k * step  # noqa: E731
    body = [f'<rect x="{x0}" y="{y - 5}" width="{x1 - x0}" height="10" fill="#e9edf1" stroke="{INK}" stroke-width="1.6"/>']
    body += [line(X(k), y - 5, X(k), y + 5, INK, 1) for k in range(1, n)]
    px = X(pivot)
    body.append(f'<polygon points="{px},{y + 5} {px - 13},{y + 30} {px + 13},{y + 30}" fill="{BG}" stroke="{INK}" stroke-width="1.6"/>')
    body.append(line(px - 22, y + 30, px + 22, y + 30, INK, 2))
    lx = X(load_at)
    body += [line(lx, y + 5, lx, y + 40, INK, 1.4), f'<rect x="{lx - 16}" y="{y + 40}" width="32" height="26" fill="#cfd8e3" stroke="{INK}" stroke-width="1.6"/>',
             text(lx, y + 84, load, 12.5)]
    fx = X(force_at)
    body += [arrow(fx, y + 5, fx, y + 62, ACCENT2, 2.4), text(fx + 8, y + 50, force, 13, ACCENT2, "start", "700")]
    return svg(440, 210, "ბერკეტი", body)


def mirror_figure(alpha: int) -> str:
    """A ray falls on a flat mirror at angle alpha to the mirror surface."""
    cx, y = 220, 170
    a = math.radians(alpha)
    L = 150
    sx, sy = cx - L * math.cos(a), y - L * math.sin(a)
    body = [line(70, y, 370, y, INK, 2.4)]
    body += [line(80 + 14 * k, y, 70 + 14 * k, y + 12, INK, 1) for k in range(22)]
    body += [arrow(sx, sy, cx - 4 * math.cos(a), y - 4 * math.sin(a), ACCENT, 2.4),
             line(cx, y, cx, y - 120, MUTED, 1.2, "5 4")]
    r = 38
    body.append(f'<path d="M {cx - r:.1f} {y} A {r} {r} 0 0 1 {cx - r * math.cos(a):.1f} {y - r * math.sin(a):.1f}" fill="none" stroke="{ACCENT2}" stroke-width="1.6"/>')
    body.append(text(cx - r - 8 - 14 * math.cos(a / 2), y - 10 - 10 * math.sin(a / 2), f"{alpha}°", 13, ACCENT2, "end", "700"))
    body.append(text(300, y + 32, "სარკე", 12, MUTED))
    return svg(440, 220, "სარკეზე დაცემული სხივი", body)


def vectors_figure(vecs: Sequence[tuple[int, int, str]], cells: int = 6, cell: int = 26, note: str = "") -> str:
    """Force vectors from one point on a square grid (dx, dy in cells, y up)."""
    size = 2 * cells * cell
    ox, oy = 30 + cells * cell, 20 + cells * cell
    body = []
    for k in range(-cells, cells + 1):
        body.append(line(ox + k * cell, 20, ox + k * cell, 20 + size, GRID, 1))
        body.append(line(30, oy + k * cell, 30 + size, oy + k * cell, GRID, 1))
    for i, (dx, dy, name) in enumerate(vecs):
        ex, ey = ox + dx * cell, oy - dy * cell
        body.append(arrow(ox, oy, ex, ey, [ACCENT, ACCENT2, "#15803d"][i % 3], 2.6, 10))
        body.append(text(ex + (10 if dx >= 0 else -10), ey - 6, name, 13, INK, "start" if dx >= 0 else "end", "700"))
    body.append(f'<circle cx="{ox}" cy="{oy}" r="5" fill="{INK}"/>')
    w = size + 60
    if note:
        body.append(text(w - 8, size + 40, note, 11.5, MUTED, "end"))
    return svg(int(w), int(size + 50), "ძალების ვექტორები", body)
