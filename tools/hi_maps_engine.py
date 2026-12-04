"""A small SVG map renderer for the history map task (stage h5).

Coastlines, lakes, rivers and present-day country shapes come from Natural Earth (public domain,
https://www.naturalearthdata.com). Historical regions are hand-drawn lon/lat polygons, clipped to land (or to a
country), so their coasts are real while inland borders are schematic. Output: one self-contained SVG per map
(no fonts embedded — the app's Georgian font is inherited when the SVG is placed inline).

Needs ``shapely`` and ``pyshp`` (build time only; the app itself does not use them).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import shapefile
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Point, Polygon, box, shape
from shapely.ops import unary_union

SEA, LAND, COAST, RIVER = "#d7e6f0", "#f3eee2", "#8aa3b5", "#7fa8cc"
TEXT, HALO = "#2b2b2b", "#ffffff"


class NE:
    """Natural Earth layers, read once."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self._cache: dict[str, Any] = {}

    def _read(self, name: str) -> list[tuple[dict[str, Any], Any]]:
        if name not in self._cache:
            r = shapefile.Reader(str(self.folder / name / name), encoding="utf-8")
            fields = [f[0] for f in r.fields[1:]]
            self._cache[name] = [(dict(zip(fields, sr.record)), shape(sr.shape.__geo_interface__)) for sr in r.shapeRecords()
                                 if sr.shape.shapeType != shapefile.NULL]
        return self._cache[name]

    def land(self, res: str) -> Any:
        key = f"land{res}"
        if key not in self._cache:
            self._cache[key] = unary_union([g for _, g in self._read(f"ne_{res}_land")])
        return self._cache[key]

    def lakes(self) -> Any:
        return unary_union([g for _, g in self._read("ne_50m_lakes")])

    def rivers(self, res: str, names: set[str]) -> dict[str, Any]:
        out: dict[str, list[Any]] = {}
        for rec, g in self._read(f"ne_{res}_rivers_lake_centerlines"):
            if rec.get("name") in names:
                out.setdefault(rec["name"], []).append(g)
        return {k: unary_union(v) for k, v in out.items()}

    def admin1(self, admin: str, *names: str) -> Any:
        """First-level divisions (Natural Earth ne_10m_admin_1_states_provinces), by English name."""
        rows = [(rec, g) for rec, g in self._read("ne_10m_admin_1_states_provinces") if rec.get("admin") == admin]
        found = [g for rec, g in rows if rec.get("name") in names or rec.get("name_en") in names]
        if len(found) != len(names):
            raise KeyError(f"Natural Earth admin-1 lookup failed for {names}")
        return unary_union(found)

    def country(self, *names: str) -> Any:
        rows = self._read("ne_50m_admin_0_countries")
        found = [g for rec, g in rows if rec.get("ADMIN") in names or rec.get("NAME") in names]
        missing = [n for n in names if not any(rec.get("ADMIN") == n or rec.get("NAME") == n for rec, _ in rows)]
        if missing:
            raise KeyError(f"Natural Earth has no country {missing}")
        return unary_union(found)


@dataclass
class Map:
    id: str
    bbox: tuple[float, float, float, float]          # lon0, lat0, lon1, lat1
    title: str
    subtitle: str = ""
    width: int = 960
    res: str = "50m"
    rivers: dict[str, str] = field(default_factory=dict)       # Natural Earth name → label ("" = no label)
    regions: list[dict[str, Any]] = field(default_factory=list)
    lines: list[dict[str, Any]] = field(default_factory=list)  # borders / front lines
    arrows: list[dict[str, Any]] = field(default_factory=list)
    points: list[dict[str, Any]] = field(default_factory=list)
    labels: list[dict[str, Any]] = field(default_factory=list)
    legend: list[dict[str, Any]] = field(default_factory=list)
    legend_at: str = "bl"                                     # bl | br | tr | tl
    title_at: str = "tl"
    simplify: float = 1.0                                     # coastline simplification factor (world maps: >1)
    num_size: float = 1.0                                     # size of the numbered markers (contour maps: larger)

    # ------------------------------------------------------------ projection
    def __post_init__(self) -> None:
        lon0, lat0, lon1, lat1 = self.bbox
        self.k = math.cos(math.radians((lat0 + lat1) / 2))
        self.s = self.width / ((lon1 - lon0) * self.k)
        self.height = round((lat1 - lat0) * self.s)

    def xy(self, lon: float, lat: float) -> tuple[float, float]:
        lon0, _, _, lat1 = self.bbox
        return (lon - lon0) * self.k * self.s, (lat1 - lat) * self.s

    def _path(self, geom: Any) -> str:
        parts: list[str] = []

        def ring(coords: Any, close: bool) -> None:
            pts = [self.xy(x, y) for x, y in coords]
            if len(pts) < 2:
                return
            parts.append("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + (" Z" if close else ""))

        def walk(g: Any) -> None:
            if g.is_empty:
                return
            if isinstance(g, Polygon):
                ring(g.exterior.coords, True)
                for i in g.interiors:
                    ring(i.coords, True)
            elif isinstance(g, LineString):
                ring(g.coords, False)
            elif hasattr(g, "geoms"):
                for sub in g.geoms:
                    walk(sub)

        walk(geom)
        return " ".join(parts)

    # ------------------------------------------------------------ render
    def render(self, ne: NE) -> str:
        lon0, lat0, lon1, lat1 = self.bbox
        frame = box(lon0 - 0.5, lat0 - 0.5, lon1 + 0.5, lat1 + 0.5)
        tol = (lon1 - lon0) / 1400 * self.simplify
        land = ne.land(self.res).intersection(frame).simplify(tol, preserve_topology=True)
        if self.simplify > 1:                                  # small-scale maps: drop islands smaller than a few pixels
            land = _drop_small(land, (tol * 6) ** 2)
        defs: list[str] = []
        body: list[str] = [f'<rect width="{self.width}" height="{self.height}" fill="{SEA}"/>',
                           f'<path d="{self._path(land)}" fill="{LAND}" stroke="{COAST}" stroke-width="0.8"/>']
        hatches: dict[str, str] = {}
        done: dict[str, Any] = {}
        for r in self.regions:
            geom = self._region_geom(r, ne, land, frame, tol)
            for c in r.get("minus_countries", []):
                geom = geom.difference(ne.country(c).buffer(0))
            for name in r.get("minus_regions", []):
                geom = geom.difference(done[name])
            done[r["label"]] = geom
            fill = r.get("fill", "none")
            if r.get("hatch"):
                pid = hatches.setdefault(r["hatch"], f"h{len(hatches)}")
                if len(defs) < len(hatches) + 99 and f'id="{pid}"' not in "".join(defs):
                    defs.append(f'<pattern id="{pid}" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                                f'<rect width="8" height="8" fill="{fill if fill != "none" else "transparent"}"/>'
                                f'<line x1="0" y1="0" x2="0" y2="8" stroke="{r["hatch"]}" stroke-width="3"/></pattern>')
                fill = f"url(#{pid})"
            r["_geom"] = geom
            body.append(f'<path d="{self._path(geom)}" fill="{fill}" fill-opacity="{r.get("opacity", 0.85)}" '
                        f'stroke="{r.get("stroke", "#6d6d6d")}" stroke-width="{r.get("stroke_width", 0.9)}" stroke-linejoin="round"/>')
        lakes = ne.lakes().intersection(frame)
        if self.simplify > 1:
            lakes = _drop_small(lakes.simplify(tol, preserve_topology=True), (tol * 4) ** 2)
        if not lakes.is_empty:
            body.append(f'<path d="{self._path(lakes)}" fill="{SEA}" stroke="{COAST}" stroke-width="0.6"/>')
        for name, g in ne.rivers(self.res, set(self.rivers)).items():
            g = g.intersection(frame).simplify(tol)
            body.append(f'<path d="{self._path(g)}" fill="none" stroke="{RIVER}" stroke-width="1.4" stroke-linecap="round"/>')
        for ln in self.lines:
            dash = ' stroke-dasharray="7 4"' if ln.get("dashed") else ""
            d = _smooth([self.xy(*q) for q in ln["pts"]]) if ln.get("smooth") else self._path(LineString(ln["pts"]))
            body.append(f'<path d="{d}" fill="none" stroke="{ln.get("color", "#333")}" stroke-linecap="round" '
                        f'stroke-width="{ln.get("width", 2)}"{dash} stroke-linejoin="round"/>')
        for a in self.arrows:
            mid = f"a{abs(hash(a['color'])) % 10**6}"
            if f'id="{mid}"' not in "".join(defs):
                defs.append(f'<marker id="{mid}" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
                            f'<path d="M0,0 L10,5 L0,10 Z" fill="{a["color"]}"/></marker>')
            pts = [self.xy(*p) for p in a["pts"]]
            dash = ' stroke-dasharray="9 5"' if a.get("dashed") else ""
            body.append(f'<path d="{_smooth(pts)}" fill="none" stroke="{HALO}" stroke-width="{a.get("width", 3.2) + 2.4}" '
                        'stroke-linecap="round" opacity="0.8"/>')
            body.append(f'<path d="{_smooth(pts)}" fill="none" stroke="{a["color"]}" stroke-width="{a.get("width", 3.2)}"{dash} '
                        f'stroke-linecap="round" marker-end="url(#{mid})"/>')
        for lb in self.labels:
            x, y = self.xy(lb["at"][0], lb["at"][1])
            size = lb.get("size", 13)
            style = ' font-style="italic"' if lb.get("italic") else ""
            weight = f' font-weight="{lb["weight"]}"' if lb.get("weight") else ""
            color = lb.get("color", "#5b6b7a" if lb.get("italic") else TEXT)
            for k, line in enumerate(lb["text"].split("\n")):
                body.append(_text(x, y + k * size * 1.15, line, size, color, anchor="middle", extra=style + weight,
                                  spacing=lb.get("spacing")))
        for p in self.points:
            body.extend(self._point(p))
        body.extend(self._legend())
        body.extend(self._title())
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" role="img" '
                f'aria-label="{_esc(self.title)}" font-family="Noto Sans Georgian, Sylfaen, sans-serif">'
                f'<defs>{"".join(defs)}</defs>{"".join(body)}'
                f'<rect width="{self.width}" height="{self.height}" fill="none" stroke="#7d8a96" stroke-width="2"/></svg>')

    def _region_geom(self, r: dict[str, Any], ne: NE, land: Any, frame: Any, tol: float) -> Any:
        if "admin1" in r:
            geom = self.__class__._admin1(ne, r["admin1"]).intersection(frame).simplify(tol / 2, preserve_topology=True)
        elif "countries" in r:
            geom = ne.country(*r["countries"]).intersection(frame).simplify(tol, preserve_topology=True)
            if "poly" in r:
                geom = geom.intersection(Polygon(r["poly"]))
        else:
            geom = Polygon(r["poly"])
            clip = r.get("clip", "land")
            if clip == "land":
                geom = geom.intersection(land)
            elif isinstance(clip, (list, tuple)):
                geom = geom.intersection(ne.country(*clip).simplify(tol, preserve_topology=True)).intersection(land)
        for m in r.get("minus", []):
            geom = geom.difference(Polygon(m) if isinstance(m, list) else m)
        if not geom.is_valid:
            geom = geom.buffer(0)
        if isinstance(geom, (Polygon, MultiPolygon)) is False and hasattr(geom, "geoms"):
            geom = unary_union([g for g in geom.geoms if isinstance(g, (Polygon, MultiPolygon))])
        return geom

    @staticmethod
    def _admin1(ne: NE, spec: Any) -> Any:
        admin, names = spec[0], spec[1:]
        return ne.admin1(admin, *names)

    def _point(self, p: dict[str, Any]) -> list[str]:
        x, y = self.xy(*p["at"])
        kind = p.get("kind", "city")
        out: list[str] = []
        if kind == "city":
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="#222" stroke="#fff" stroke-width="1.2"/>')
        elif kind == "capital":
            out.append(_star(x, y, 7.5, "#b0182a"))
        elif kind == "greek":
            out.append(f'<rect x="{x - 4:.1f}" y="{y - 4:.1f}" width="8" height="8" fill="#1f5fa8" stroke="#fff" stroke-width="1.2"/>')
        elif kind in ("battle", "naval"):
            out.append(_swords(x, y, "#9b1c1c" if kind == "battle" else "#1d4f91"))
        elif kind == "peak":
            out.append(f'<path d="M{x - 7:.1f},{y + 5:.1f} L{x:.1f},{y - 7:.1f} L{x + 7:.1f},{y + 5:.1f} Z" fill="#6b4f2a" stroke="#fff" stroke-width="1"/>')
        elif kind == "lake":
            rx, ry = p.get("rx", 6), p.get("ry", 4)
            out.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx}" ry="{ry}" fill="{SEA}" stroke="{COAST}" stroke-width="1"/>')
        elif kind == "dot":
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="#2b2b2b"/>')
        elif kind == "special":
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="#fff" stroke="#b0182a" stroke-width="2.4"/>'
                       f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.2" fill="#b0182a"/>')
        if p.get("num") is not None:
            nx, ny = x + p.get("num_dx", -12), y + p.get("num_dy", -12)
            k = self.num_size
            out.append(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="{9 * k:.1f}" fill="#2b2b2b" stroke="#fff" stroke-width="{1.2 if k > 1 else 0}"/>'
                       + _text(nx, ny + 4.5 * k, str(p["num"]), round(12 * k, 1), "#fff", anchor="middle", halo=False, extra=' font-weight="700"'))
        if p.get("label"):
            dx, dy = p.get("dx", 8), p.get("dy", 4)
            anchor = p.get("anchor", "start" if dx >= 0 else "end")
            size = p.get("size", 12.5 if kind not in ("battle", "naval") else 12)
            weight = ' font-weight="700"' if kind == "capital" or p.get("bold") else ""
            color = "#7a1414" if kind == "battle" else "#173f73" if kind == "naval" else TEXT
            for k, line in enumerate(p["label"].split("\n")):
                out.append(_text(x + dx, y + dy + k * size * 1.15, line, size, color, anchor=anchor, extra=weight))
        return out

    def _legend(self) -> list[str]:
        if not self.legend:
            return []
        w, pad, row = 330, 12, 22
        lines: list[tuple[dict[str, Any], list[str]]] = [(e, _wrap(e["text"], 36)) for e in self.legend]
        h = pad * 2 + 20 + sum(row + (len(t) - 1) * 15 for _, t in lines)
        x0 = 12 if self.legend_at[1] == "l" else self.width - w - 12
        y0 = self.height - h - 12 if self.legend_at[0] == "b" else 12
        out = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="6" fill="#ffffff" fill-opacity="0.93" stroke="#8c99a5"/>',
               _text(x0 + pad, y0 + pad + 12, "პირობითი ნიშნები", 13, TEXT, halo=False, extra=' font-weight="700"')]
        y = y0 + pad + 20
        for e, text in lines:
            cy = y + row / 2
            sx = x0 + pad
            t = e["type"]
            if t == "fill":
                fill = e.get("color", "none")
                if e.get("hatch"):
                    hatch_id = f"lg{abs(hash((fill, e['hatch']))) % 10**6}"
                    out.append(f'<defs><pattern id="{hatch_id}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                               f'<rect width="6" height="6" fill="{fill if fill != "none" else "#fff"}"/>'
                               f'<line x1="0" y1="0" x2="0" y2="6" stroke="{e["hatch"]}" stroke-width="2.4"/></pattern></defs>')
                    fill = f"url(#{hatch_id})"
                out.append(f'<rect x="{sx}" y="{cy - 8}" width="30" height="16" fill="{fill}" stroke="#6d6d6d"/>')
            elif t == "arrow":
                dash = ' stroke-dasharray="7 4"' if e.get("dashed") else ""
                out.append(f'<path d="M{sx},{cy} L{sx + 24},{cy}" stroke="{e["color"]}" stroke-width="3.2"{dash}/>'
                           f'<path d="M{sx + 22},{cy - 6} L{sx + 31},{cy} L{sx + 22},{cy + 6} Z" fill="{e["color"]}"/>')
            elif t == "line":
                dash = ' stroke-dasharray="7 4"' if e.get("dashed") else ""
                out.append(f'<path d="M{sx},{cy} L{sx + 30},{cy}" stroke="{e["color"]}" stroke-width="{e.get("width", 2.5)}"{dash}/>')
            elif t == "river":
                out.append(f'<path d="M{sx},{cy + 3} C{sx + 10},{cy - 6} {sx + 20},{cy + 8} {sx + 30},{cy - 2}" fill="none" stroke="{RIVER}" stroke-width="1.8"/>')
            else:
                out.extend(self._point({"at": (0, 0), "kind": t})[:1])
                out[-1] = _shift(out[-1], self.xy(0, 0), (sx + 15, cy))
            for k, line in enumerate(text):
                out.append(_text(sx + 40, cy + 4.5 + k * 15, line, 12, TEXT, halo=False))
            y += row + (len(text) - 1) * 15
        return out

    def _title(self) -> list[str]:
        w = max(len(self.title), len(self.subtitle)) * 8.6 + 28
        x0 = 12 if self.title_at[1] == "l" else self.width - w - 12
        y0 = 12 if self.title_at[0] == "t" else self.height - 62
        out = [f'<rect x="{x0}" y="{y0}" width="{w:.0f}" height="{50 if self.subtitle else 32}" rx="6" fill="#ffffff" '
               'fill-opacity="0.93" stroke="#8c99a5"/>',
               _text(x0 + 14, y0 + 22, self.title, 15, TEXT, halo=False, extra=' font-weight="700"')]
        if self.subtitle:
            out.append(_text(x0 + 14, y0 + 40, self.subtitle, 11.5, "#5b6b7a", halo=False))
        return out


# ------------------------------------------------------------------ helpers
def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _text(x: float, y: float, s: str, size: float, color: str, anchor: str = "start", halo: bool = True,
          extra: str = "", spacing: float | None = None) -> str:
    h = f' stroke="{HALO}" stroke-width="3" paint-order="stroke" stroke-linejoin="round"' if halo else ""
    sp = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}"{h}{sp}{extra}>'
            f'{_esc(s)}</text>')


def _wrap(s: str, n: int) -> list[str]:
    words, lines, cur = s.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur] if cur else lines


def _star(x: float, y: float, r: float, color: str) -> str:
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f"{x + rr * math.cos(a):.1f},{y + rr * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{color}" stroke="#fff" stroke-width="1.2"/>'


def _swords(x: float, y: float, color: str) -> str:
    return (f'<g stroke-linecap="round"><circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="#fff" fill-opacity="0.85"/>'
            f'<path d="M{x - 6:.1f},{y - 6:.1f} L{x + 6:.1f},{y + 6:.1f} M{x + 6:.1f},{y - 6:.1f} L{x - 6:.1f},{y + 6:.1f}" '
            f'stroke="{color}" stroke-width="2.6"/>'
            f'<path d="M{x - 6:.1f},{y + 2:.1f} L{x - 2:.1f},{y + 6:.1f} M{x + 6:.1f},{y + 2:.1f} L{x + 2:.1f},{y + 6:.1f}" '
            f'stroke="{color}" stroke-width="2"/></g>')


def _shift(svg: str, frm: tuple[float, float], to: tuple[float, float]) -> str:
    dx, dy = to[0] - frm[0], to[1] - frm[1]
    return f'<g transform="translate({dx:.1f},{dy:.1f})">{svg}</g>'


def _smooth(pts: list[tuple[float, float]]) -> str:
    """Catmull-Rom through the points, as cubic Béziers."""
    if len(pts) < 3:
        return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    d = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d.append(f"C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    return " ".join(d)


def _drop_small(geom: Any, min_area: float) -> Any:
    parts = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    return unary_union([g for g in parts if isinstance(g, Polygon) and g.area >= min_area]) if parts else geom


def contains(geom: Any, lon: float, lat: float) -> bool:
    return geom.contains(Point(lon, lat))


__all__ = ["NE", "Map", "contains", "MultiLineString"]
