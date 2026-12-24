"""Baukasten für Plasma-/KSvg-Rahmen ("9-slice") als SVG.

KSvg zeichnet einen Rahmen aus neun Elementen: vier Ecken (feste Größe), vier
Ränder (in einer Richtung gestreckt) und die Mitte (in beide Richtungen gestreckt).
Jedes Element ist ein eigenes Objekt mit eigener id, z. B. "normal-topleft".

Dieser Baukasten beschreibt einen Rahmen als Ganzes (Schichten aus abgerundeten
Rechtecken und Ringen) und schneidet daraus die neun Teile – rechnerisch, ohne
clipPath, weil Qt SVG clipPath nicht zuverlässig anwendet (siehe DECISIONS.md).

    doc = SvgDoc()
    g = doc.linear_gradient([(0, "#fff"), (1, "#000")], y1=0, y2=30)
    doc.frame("normal", w=40, h=30, borders=(4, 4, 4, 4), radii=3,
              layers=[Fill(g), Ring(0, 1, "#1E54C4")], margins=(3, 6, 3, 6))
    doc.write(path)
"""
import math
from dataclasses import dataclass, field

ARC_STEPS = 12  # Polygonpunkte je Viertelkreis


def _fmt(v):
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def rounded_rect_polygon(x, y, w, h, radii):
    """Konvexes Polygon eines Rechtecks mit Eckradien (tl, tr, br, bl)."""
    tl, tr, br, bl = (max(0.0, min(r, w / 2, h / 2)) for r in radii)
    pts = []

    def arc(cx, cy, r, a0):
        if r <= 0:
            pts.append((cx, cy))
            return
        for i in range(ARC_STEPS + 1):
            a = math.radians(a0 + 90 * i / ARC_STEPS)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))

    arc(x + tl, y + tl, tl, 180)          # oben links
    arc(x + w - tr, y + tr, tr, 270)      # oben rechts
    arc(x + w - br, y + h - br, br, 0)    # unten rechts
    arc(x + bl, y + h - bl, bl, 90)       # unten links
    return pts


def clip_polygon(poly, rx, ry, rw, rh):
    """Sutherland-Hodgman: konvexes Polygon auf ein Rechteck zuschneiden."""
    def clip(points, inside, intersect):
        out = []
        for i, cur in enumerate(points):
            prev = points[i - 1]
            if inside(cur):
                if not inside(prev):
                    out.append(intersect(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(intersect(prev, cur))
        return out

    def ix(x):
        return lambda p, q: (x, p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]))

    def iy(y):
        return lambda p, q: (p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]), y)

    x0, y0, x1, y1 = rx, ry, rx + rw, ry + rh
    for inside, inter in (
        (lambda p: p[0] >= x0, ix(x0)),
        (lambda p: p[0] <= x1, ix(x1)),
        (lambda p: p[1] >= y0, iy(y0)),
        (lambda p: p[1] <= y1, iy(y1)),
    ):
        if not poly:
            break
        poly = clip(poly, inside, inter)
    return poly


def _area(poly):
    return abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))) / 2


def _path_d(polys, holes=()):
    """Pfad aus Flächen und Löchern. Löcher laufen andersherum (fill-rule nonzero):
    So heben sich Kanten, die nach dem Zuschneiden genau übereinanderliegen, beim
    Kantenglätten exakt auf – mit evenodd blieben dort feine Haarlinien stehen."""
    polys = list(polys) + [list(reversed(h)) for h in holes]
    parts = []
    for poly in polys:
        if len(poly) < 3 or _area(poly) < 1e-6:
            continue
        parts.append("M" + " L".join(f"{_fmt(x)},{_fmt(y)}" for x, y in poly) + " Z")
    return " ".join(parts)


def _norm_radii(r):
    return (r, r, r, r) if isinstance(r, (int, float)) else tuple(r)


@dataclass
class Fill:
    """Fläche des Rahmens, um `inset` nach innen versetzt."""
    paint: str
    inset: float = 0
    opacity: float = 1.0


@dataclass
class Ring:
    """Ring zwischen Abstand `inset` und `inset + width` vom Außenrand (Rahmenlinie)."""
    inset: float
    width: float
    paint: str
    opacity: float = 1.0
    sides: str = "trbl"   # nur diese Seiten zeichnen (für Lichtkanten oben/links)


@dataclass
class Band:
    """Waagerechter oder senkrechter Streifen innerhalb der Fläche (z. B. Lichtkante)."""
    side: str       # "top", "bottom", "left", "right"
    offset: float   # Abstand vom Außenrand
    width: float
    paint: str
    opacity: float = 1.0


@dataclass
class Rect:
    """Rechteck relativ zur linken oberen Ecke der Form, an den Eckrundungen beschnitten.
    Negative x/y zählen vom rechten/unteren Rand (−1 = letzte Spalte/Zeile);
    w/h = None heißt „bis zum Rand“."""
    x: float
    y: float
    w: float
    h: float
    paint: str
    opacity: float = 1.0


@dataclass
class SvgDoc:
    defs: list = field(default_factory=list)
    body: list = field(default_factory=list)
    cursor_y: float = 0
    width: float = 0
    _gid: int = 0
    ids: list = field(default_factory=list)

    # --- Farben ------------------------------------------------------------------
    def linear_gradient(self, stops, x1=0, y1=0, x2=None, y2=None):
        """Verlauf in Dokumentkoordinaten (userSpaceOnUse). Ohne x2/y2: senkrecht."""
        self._gid += 1
        gid = f"g{self._gid}"
        if x2 is None and y2 is None:
            x2, y2 = x1, y1 + 1
        x2 = x1 if x2 is None else x2
        y2 = y1 if y2 is None else y2
        stop_xml = "".join(
            f'<stop offset="{_fmt(o)}" stop-color="{c}"' + (f' stop-opacity="{_fmt(a)}"' if a != 1 else "") + "/>"
            for o, c, a in ((s if len(s) == 3 else (*s, 1)) for s in stops)
        )
        self.defs.append(
            f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" '
            f'x1="{_fmt(x1)}" y1="{_fmt(y1)}" x2="{_fmt(x2)}" y2="{_fmt(y2)}">{stop_xml}</linearGradient>'
        )
        return f"url(#{gid})"

    # --- Platz im Dokument -------------------------------------------------------
    def place(self, w, h, gap=8):
        """Reserviert Platz für ein Objekt der Größe w×h und liefert (x, y)."""
        y = self.cursor_y + gap
        self.cursor_y = y + h
        self.width = max(self.width, w + 2 * gap)
        return gap, y

    def _add_id(self, ident):
        if ident in self.ids:
            raise ValueError(f"doppelte id: {ident}")
        self.ids.append(ident)

    def hint(self, ident, w=1, h=1):
        x, y = self.place(w, h, gap=2)
        self._add_id(ident)
        self.body.append(
            f'<rect id="{ident}" x="{_fmt(x)}" y="{_fmt(y)}" width="{_fmt(w)}" height="{_fmt(h)}" '
            f'fill="#000000" fill-opacity="0"/>'
        )

    def raw(self, ident, x, y, w, h, inner):
        """Beliebiger Inhalt als benanntes Element (Rahmenrechteck legt die Größe fest)."""
        self._add_id(ident)
        self.body.append(
            f'<g id="{ident}"><rect x="{_fmt(x)}" y="{_fmt(y)}" width="{_fmt(w)}" height="{_fmt(h)}" '
            f'fill="#000000" fill-opacity="0"/>{inner}</g>'
        )

    # --- Rahmen ------------------------------------------------------------------
    def frame(self, prefix, w, h, borders, radii, layers, margins=None, pieces=None,
              origin=None, gradient_factory=None, pad=(0, 0, 0, 0), center_id=None):
        """Schneidet einen Rahmen in die neun KSvg-Teile.

        borders: (oben, rechts, unten, links) – Größe der Rand-/Eckteile
        margins: (oben, rechts, unten, links) – Inhaltsabstand (hint-*-margin), optional
        gradient_factory(x, y): liefert Schichten mit Verläufen an der richtigen Stelle
        pad: (oben, rechts, unten, links) – durchsichtiger Abstand zwischen Teilgrenze und Form.
             Nötig, wo Plasma den Rahmen auf die volle Fläche legt (Fensterliste füllt die
             ganze Leistenhöhe), der Knopf aber Luft haben soll. Muss in borders enthalten sein.
        center_id: eigener Name für das Mittelstück (Kvantum: „name-zustand“ statt „…-center“)
        """
        x0, y0 = origin if origin else self.place(w, h)
        if gradient_factory:
            layers = gradient_factory(x0, y0)
        radii = _norm_radii(radii)
        bt, br, bb, bl = borders
        pt, pr, pb, pl = pad
        if pt > bt or pr > br or pb > bb or pl > bl:
            raise ValueError(f"{prefix}: pad {pad} größer als borders {borders}")
        sx, sy, sw, sh = x0 + pl, y0 + pt, w - pl - pr, h - pt - pb
        pre = f"{prefix}-" if prefix else ""
        cols = ((x0, bl), (x0 + bl, w - bl - br), (x0 + w - br, br))
        rows = ((y0, bt), (y0 + bt, h - bt - bb), (y0 + h - bb, bb))
        names = (("topleft", "top", "topright"), ("left", "center", "right"),
                 ("bottomleft", "bottom", "bottomright"))
        for ri, (py, ph) in enumerate(rows):
            for ci, (px, pw) in enumerate(cols):
                name = names[ri][ci]
                if pieces is not None and name not in pieces:
                    continue
                if pw <= 0 or ph <= 0:
                    continue
                ident = center_id if (name == "center" and center_id) else pre + name
                self._add_id(ident)
                shapes = [
                    f'<rect x="{_fmt(px)}" y="{_fmt(py)}" width="{_fmt(pw)}" height="{_fmt(ph)}" '
                    f'fill="#000000" fill-opacity="0"/>'
                ]
                for layer in layers:
                    d = self._layer_path(layer, sx, sy, sw, sh, radii, px, py, pw, ph)
                    if not d:
                        continue
                    op = f' fill-opacity="{_fmt(layer.opacity)}"' if layer.opacity != 1 else ""
                    shapes.append(f'<path d="{d}" fill="{layer.paint}"{op}/>')
                self.body.append(f'<g id="{ident}">' + "".join(shapes) + "</g>")
        if margins:
            for side, m in zip(("top", "right", "bottom", "left"), margins):
                vertical = side in ("top", "bottom")
                self.hint(f"{pre}hint-{side}-margin", w=1 if vertical else m, h=m if vertical else 1)
        return x0, y0

    @staticmethod
    def _layer_path(layer, x0, y0, w, h, radii, px, py, pw, ph):
        if isinstance(layer, Fill):
            i = layer.inset
            outer = rounded_rect_polygon(x0 + i, y0 + i, w - 2 * i, h - 2 * i,
                                         [max(0, r - i) for r in radii])
            return _path_d([clip_polygon(outer, px, py, pw, ph)])
        if isinstance(layer, Ring):
            i, t = layer.inset, layer.width
            outer = rounded_rect_polygon(x0 + i, y0 + i, w - 2 * i, h - 2 * i,
                                         [max(0, r - i) for r in radii])
            inner = rounded_rect_polygon(x0 + i + t, y0 + i + t, w - 2 * (i + t), h - 2 * (i + t),
                                         [max(0, r - i - t) for r in radii])
            if layer.sides != "trbl":
                # nur bestimmte Seiten: Ring auf Randstreifen beschränken
                # (oben = vom Außenrand bis unter die Eckrundung usw.)
                # Waagerechte Streifen nehmen eine Ecke nur mit, wenn auch die senkrechte
                # Nachbarseite gezeichnet wird; senkrechte Streifen lassen die Ecken immer
                # aus. So gibt es weder doppelte Deckung noch Striche in fremden Ecken.
                tl, tr, br, bl = radii
                cap_t, cap_b = i + t + max(tl, tr), i + t + max(bl, br)
                sides = layer.sides

                def hspan(r_left, r_right):
                    a = x0 if "l" in sides else x0 + i + t + r_left
                    b = x0 + w if "r" in sides else x0 + w - i - t - r_right
                    return a, b - a

                tx, tw = hspan(tl, tr)
                bx, bw = hspan(bl, br)
                strips = {
                    "t": (tx, y0, tw, cap_t),
                    "b": (bx, y0 + h - cap_b, bw, cap_b),
                    "l": (x0, y0 + cap_t, i + t + max(tl, bl), h - cap_t - cap_b),
                    "r": (x0 + w - i - t - max(tr, br), y0 + cap_t, i + t + max(tr, br), h - cap_t - cap_b),
                }
                d_parts = []
                for side in sides:
                    sx, sy, sw, sh = strips[side]
                    cx0, cy0 = max(sx, px), max(sy, py)
                    cx1, cy1 = min(sx + sw, px + pw), min(sy + sh, py + ph)
                    if cx1 <= cx0 or cy1 <= cy0:
                        continue
                    o = clip_polygon(outer, cx0, cy0, cx1 - cx0, cy1 - cy0)
                    n = clip_polygon(inner, cx0, cy0, cx1 - cx0, cy1 - cy0)
                    d_parts.append(_path_d([o], [n]))
                return " ".join(p for p in d_parts if p)
            return _path_d([clip_polygon(outer, px, py, pw, ph)], [clip_polygon(inner, px, py, pw, ph)])
        if isinstance(layer, Band):
            fill = rounded_rect_polygon(x0, y0, w, h, radii)
            o, t = layer.offset, layer.width
            rect = {
                "top": (x0, y0 + o, w, t), "bottom": (x0, y0 + h - o - t, w, t),
                "left": (x0 + o, y0, t, h), "right": (x0 + w - o - t, y0, t, h),
            }[layer.side]
            cx0, cy0 = max(rect[0], px), max(rect[1], py)
            cx1, cy1 = min(rect[0] + rect[2], px + pw), min(rect[1] + rect[3], py + ph)
            if cx1 <= cx0 or cy1 <= cy0:
                return ""
            return _path_d([clip_polygon(fill, cx0, cy0, cx1 - cx0, cy1 - cy0)])
        if isinstance(layer, Rect):
            fill = rounded_rect_polygon(x0, y0, w, h, radii)
            rx = x0 + (layer.x if layer.x >= 0 else w + layer.x)
            ry = y0 + (layer.y if layer.y >= 0 else h + layer.y)
            rw = (x0 + w - rx) if layer.w is None else layer.w
            rh = (y0 + h - ry) if layer.h is None else layer.h
            cx0, cy0 = max(rx, px), max(ry, py)
            cx1, cy1 = min(rx + rw, px + pw), min(ry + rh, py + ph)
            if cx1 <= cx0 or cy1 <= cy0:
                return ""
            return _path_d([clip_polygon(fill, cx0, cy0, cx1 - cx0, cy1 - cy0)])
        raise TypeError(layer)

    def flag(self, ident):
        """Schalter-Element wie hint-stretch-borders (nur die id zählt)."""
        self.hint(ident)

    def render(self, comment=""):
        h = self.cursor_y + 8
        head = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            + (f"<!-- {comment} -->\n" if comment else "")
            + f'<svg xmlns="http://www.w3.org/2000/svg" width="{_fmt(self.width)}" height="{_fmt(h)}" '
            f'viewBox="0 0 {_fmt(self.width)} {_fmt(h)}">\n'
        )
        defs = "<defs>\n" + "\n".join(self.defs) + "\n</defs>\n" if self.defs else ""
        return head + defs + "\n".join(self.body) + "\n</svg>\n"
