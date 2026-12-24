#!/usr/bin/env python3
"""Zeichnet das Icon-Theme Luna (eigene Entwürfe im XP-Stil) nach src/icons/luna-icons.

Aufruf:
  python3 tools/make-icons.py           # schreibt das Theme (SVGs, Aliase, index.theme)
  python3 tools/make-icons.py --check   # prüft nur, ob die Dateien aktuell sind
  python3 tools/make-icons.py --list    # zeigt alle Namen mit Aliasen

Stil: leicht schräg von oben, weiche Verläufe, dunkle Konturlinie. Keine Microsoft-Grafiken,
nichts nachgezeichnet. Alles, was hier fehlt, erbt das Theme von Breeze.

Ordner:
  48/<Kontext>/        Zeichnung auf 48×48, für 23 px und größer
  16/<Kontext>/        vereinfachte Zeichnung auf 16×16, bis 22 px
  scalable/<Kontext>/  einfache Zeichen, eine Zeichnung für alle Größen

Nur Mittel, die Qt SVG sicher kann: Pfade, lineare/radiale Verläufe, Deckkraft, Transformationen
(keine Filter, keine Masken, keine clipPaths, keine Schrift).

Vorsicht bei neuen Namen: KDE und Qt kürzen einen Namen bis zum letzten „-“, bevor sie Breeze
fragen. „preferences-system“ würde hier z. B. auch „preferences-system-network“ übernehmen und
alle Seiten der Systemeinstellungen gleich aussehen lassen (siehe docs/DECISIONS.md, Phase 6).
Lizenz der Grafiken: CC-BY-SA-4.0.
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "icons" / "luna-icons"
NOTE = "erzeugt von tools/make-icons.py, nicht von Hand bearbeiten"

INK = "#33415E"        # Kontur für Blaues und Papier
FOLDER_INK = "#9A6A16"
WHITE = "#FFFFFF"
RED = (("0", "#F58A6C"), ("0.5", "#DD3B1E"), ("1", "#A91D08"))
GREEN = (("0", "#A6E88C"), ("0.5", "#46B53A"), ("1", "#1F7D1C"))
BLUE = (("0", "#BFDDFF"), ("0.5", "#5B95EC"), ("1", "#1F52B8"))
AMBER = (("0", "#FFE99A"), ("0.5", "#F8BE35"), ("1", "#D98A0E"))
PAPER = (("0", "#FFFFFF"), ("1", "#DCE6F7"))
METAL = (("0", "#FBFBFC"), ("0.5", "#CFD3DC"), ("1", "#8F96A6"))
SCREEN = (("0", "#A9D4FF"), ("0.5", "#3F86E6"), ("1", "#1747A6"))
CASE = (("0", "#FFFFFF"), ("0.55", "#E4E2D6"), ("1", "#B3AF9C"))
YELLOW_FOLDER = ("#FFFAD8", "#FFEB9E", "#F4C44C", "#DDA22C", FOLDER_INK)


class Icon:
    """Sammelt Formen und Verläufe einer Zeichnung."""

    def __init__(self, size):
        self.size, self.defs, self.body, self.ids = size, [], [], {}

    # --- Farben ---
    def _grad(self, xml):
        if xml not in self.ids:
            self.ids[xml] = f"g{len(self.ids) + 1}"
            self.defs.append(xml.replace("@", self.ids[xml]))
        return f"url(#{self.ids[xml]})"

    @staticmethod
    def _stops(stops):
        out = ""
        for s in stops:
            op = f' stop-opacity="{s[2]}"' if len(s) > 2 else ""
            out += f'<stop offset="{s[0]}" stop-color="{s[1]}"{op}/>'
        return out

    def lin(self, stops, x2=0, y2=1):
        return self._grad(f'<linearGradient id="@" x1="0" y1="0" x2="{x2}" y2="{y2}">'
                          f'{self._stops(stops)}</linearGradient>')

    def rad(self, stops, cx=0.35, cy=0.3, r=0.75):
        return self._grad(f'<radialGradient id="@" cx="{cx}" cy="{cy}" r="{r}">'
                          f'{self._stops(stops)}</radialGradient>')

    # --- Formen ---
    def path(self, d, fill="none", stroke=None, w=1.0, op=None, cap="round"):
        a = f'fill="{fill}"'
        if stroke:
            a += f' stroke="{stroke}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="{cap}"'
        if op is not None:
            a += f' opacity="{op}"'
        self.body.append(f'<path d="{d}" {a}/>')

    def rect(self, x, y, w, h, fill="none", stroke=None, sw=1.0, r=0.0, op=None):
        a = f'fill="{fill}"' + (f' stroke="{stroke}" stroke-width="{sw}"' if stroke else "")
        a += (f' rx="{r}" ry="{r}"' if r else "") + (f' opacity="{op}"' if op is not None else "")
        self.body.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" {a}/>')

    def ell(self, cx, cy, rx, ry=None, fill="none", stroke=None, w=1.0, op=None):
        a = f'fill="{fill}"' + (f' stroke="{stroke}" stroke-width="{w}"' if stroke else "")
        a += f' opacity="{op}"' if op is not None else ""
        self.body.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry if ry is not None else rx}" {a}/>')

    def shadow(self, cx, cy, rx, ry):
        self.ell(cx, cy, rx, ry, self.rad((("0", "#000000", 0.34), ("0.6", "#000000", 0.16), ("1", "#000000", 0)),
                                          0.5, 0.5, 0.5))

    def group(self, transform, draw, *args, **kw):
        self.body.append(f'<g transform="{transform}">')
        draw(self, *args, **kw)
        self.body.append("</g>")

    def svg(self):
        s = self.size
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 {s} {s}">\n'
                f"<!-- SPDX-License-Identifier: CC-BY-SA-4.0 – {NOTE} -->\n"
                + (f"<defs>{''.join(self.defs)}</defs>\n" if self.defs else "")
                + "\n".join(self.body) + "\n</svg>\n")


def poly(points):
    return "M" + " L".join(f"{round(x, 2):g},{round(y, 2):g}" for x, y in points) + " Z"


def star(cx, cy, r, inner=0.42, n=5, turn=-90):
    pts = []
    for i in range(2 * n):
        a, rr = math.radians(turn + i * 180 / n), r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return poly(pts)


def gear_path(cx, cy, r, teeth=8, depth=0.24):
    pts = []
    for i in range(teeth):
        for off, rr in ((-0.32, 1 - depth), (-0.2, 1), (0.2, 1), (0.32, 1 - depth)):
            a = (i + off) * 2 * math.pi / teeth
            pts.append((cx + r * rr * math.cos(a), cy + r * rr * math.sin(a)))
    return poly(pts)


# --- Bausteine (jeweils um den Nullpunkt oben links in ihrer eigenen Größe) --------------------

def sheet(c, w=20, h=26, fold=6, lines=0, stroke=INK, line="#8FA6D0", sw=1.1):
    """Blatt Papier mit Eselsohr."""
    c.path(f"M0,0 H{w - fold} L{w},{fold} V{h} H0 Z", c.lin(PAPER, 1, 1), stroke, sw)
    c.path(f"M{w - fold},0 V{fold} H{w} Z", "#B9CBEB", stroke, sw)
    for i in range(lines):
        y = fold + 2.5 + i * 3.4
        c.path(f"M3,{y:g} H{w - 3 - (4 if i % 3 == 2 else 0)}", stroke=line, w=1.4, cap="butt")


def photo(c, w=22, h=18):
    """Landschaftsfoto mit weißem Rand."""
    c.rect(0, 0, w, h, WHITE, INK, 1)
    x, y, iw, ih = 2, 2, w - 4, h - 4
    c.rect(x, y, iw, ih, c.lin((("0", "#5FA8F5"), ("1", "#D3EBFF"))))
    c.ell(x + iw * 0.76, y + ih * 0.28, ih * 0.15, fill="#FFE45C")
    c.path(f"M{x},{y + ih * 0.72:g} Q{x + iw * 0.3:g},{y + ih * 0.38:g} {x + iw * 0.62:g},{y + ih * 0.66:g} "
           f"T{x + iw},{y + ih * 0.6:g} V{y + ih} H{x} Z", c.lin((("0", "#7CCB4A"), ("1", "#2F8A25"))))


def note(c, color="#2C5FC4", edge="#173A84"):
    """Doppelnote, etwa 18×20."""
    c.path("M5.5,15.5 V3.2 L17,0.5 V13", stroke=edge, w=2.6)
    c.path("M5.5,4.2 L17,1.5 V5.2 L5.5,7.9 Z", color, edge, 0.8)
    c.path("M5.5,15.5 V4 M17,13 V1.5", stroke=color, w=1.3)
    c.ell(3.4, 16.2, 3.2, 2.5, c.rad((("0", "#9FC1FA"), ("1", color))), edge, 0.9)
    c.ell(14.9, 13.7, 3.2, 2.5, c.rad((("0", "#9FC1FA"), ("1", color))), edge, 0.9)


def film(c, w=22, h=16):
    """Filmstreifen."""
    c.rect(0, 0, w, h, c.lin((("0", "#5A6478"), ("1", "#20252F"))), "#141820", 1, 1)
    c.rect(1.4, 4, w - 2.8, h - 8, c.lin((("0", "#CFE6FF"), ("1", "#5B95EC"))))
    c.path(f"M{w * 0.4:g},{h * 0.34:g} L{w * 0.66:g},{h * 0.5:g} L{w * 0.4:g},{h * 0.66:g} Z", WHITE, INK, 0.7)
    n = int(w // 4)
    for i in range(n):
        for y in (1.2, h - 2.9):
            c.rect(round(1.5 + i * (w - 1) / n, 2), y, 1.9, 1.7, "#F4F6FA")


def globe(c, r=11):
    """Weltkugel (frei erfundene Landflächen)."""
    c.ell(r, r, r, fill=c.rad((("0", "#D8EEFF"), ("0.45", "#5BA2F2"), ("1", "#1645A0"))), stroke="#173A84", w=1.1)
    k = r / 11
    land = c.lin((("0", "#B6EA82"), ("1", "#3C9A2C")), 1, 1)

    def p(d):
        return " ".join(t if t.isalpha() else ",".join(f"{float(v) * k:.2f}".rstrip("0").rstrip(".")
                                                       for v in t.split(",")) for t in d.split())
    c.path(p("M 4,4.5 Q 7,1.8 10.5,2.4 Q 12,4.2 9.6,5.6 Q 9.4,8 7,8.6 Q 7.6,10.6 5,10.2 Q 2.2,9 2,8 Q 2.6,6 4,4.5 Z"), land)
    c.path(p("M 13.5,8 Q 17,6.4 19.8,8.4 Q 20.8,12 18.6,14.4 Q 16.6,18.6 14.6,17.6 Q 14.4,14.4 12.6,13.2 Q 11.4,10 13.5,8 Z"), land)
    c.path(p("M 5.6,13 Q 8.6,13 9.6,15 Q 8.8,18.6 7.4,19 Q 5,16.4 5.6,13 Z"), land)
    c.ell(r * 0.72, r * 0.5, r * 0.5, r * 0.3, WHITE, op=0.4)


def monitor(c, w=30, h=23, on=True):
    """Röhrenmonitor mit blauem Bildschirm und Fuß."""
    c.path(f"M{w * 0.36:g},{h} L{w * 0.3:g},{h + 3.6:g} H{w * 0.7:g} L{w * 0.64:g},{h} Z", c.lin(CASE), INK, 1)
    c.ell(w / 2, h + 4, w * 0.33, 1.9, c.lin(CASE), INK, 1)
    c.rect(0, 0, w, h, c.lin(CASE, 0.4, 1), INK, 1.2, 2)
    m = max(1.8, w * 0.09)
    c.rect(m, m, w - 2 * m, h - 2.5 * m, c.lin(SCREEN if on else (("0", "#7C8698"), ("1", "#2E3542")), 0.5, 1),
           "#274C8F" if on else "#2A3040", 0.9, 0.8)
    c.path(f"M{m + 0.8:g},{m + 0.8:g} H{w - m - 0.8:g} L{w * 0.5:g},{h * 0.42:g} H{m + 0.8:g} Z", WHITE, op=0.28)
    c.ell(w - m - 1.4, h - m * 0.72, 0.9, fill="#4CC53B" if on else "#8A8A80")


def lens(c, w=1.0):
    """Lupe, etwa 26×26."""
    c.path("M16.2,16.2 L24,24", stroke="#6B3B12", w=5.4 * w)
    c.path("M16.8,16.8 L23.8,23.8", stroke="#D9923F", w=3 * w)
    c.path("M13.8,13.8 L16.4,16.4", stroke="#5B6478", w=3.4 * w)
    c.ell(9.4, 9.4, 8, fill=c.rad((("0", "#FFFFFF", 0.95), ("0.55", "#CBE4FF", 0.85), ("1", "#7FB2F0", 0.85))),
          stroke="#4B5670", w=2.6 * w)
    c.ell(9.4, 9.4, 8, stroke="#C6CEDC", w=1 * w)
    c.path("M4.6,8.6 Q5.4,5 9,4.4", stroke=WHITE, w=1.7 * w)


def arrow(c, stops, edge, angle=0, size=20):
    """Dicker Pfeil nach rechts in einem Quadrat der Kantenlänge size."""
    k = size / 20
    pts = [(1, 6.4), (10, 6.4), (10, 1.2), (19, 10), (10, 18.8), (10, 13.6), (1, 13.6)]
    a = math.radians(angle)
    rot = [((x - 10) * math.cos(a) - (y - 10) * math.sin(a) + 10,
            (x - 10) * math.sin(a) + (y - 10) * math.cos(a) + 10) for x, y in pts]
    c.path(poly([(x * k, y * k) for x, y in rot]), c.lin(stops), edge, 1.1)


def badge_lock(c, k=1.0):
    """Vorhängeschloss, 12×14."""
    c.path("M3,6.5 V4.4 Q3,1 6,1 T9,4.4 V6.5", stroke="#4E5666", w=2.4 * k)
    c.path("M3,6.5 V4.4 Q3,1 6,1 T9,4.4 V6.5", stroke="#D5DAE4", w=1 * k)
    c.rect(1, 6.4, 10, 7, c.lin(AMBER), "#8A5A0A", 1, 1)
    c.path("M6,8.6 V11", stroke="#6B4406", w=1.6)


def badge_warn(c):
    """Gelbes Warndreieck, 14×13."""
    c.path("M7,1 L13.4,12.2 H0.6 Z", c.lin(AMBER), "#7A5200", 1)
    c.path("M7,4.6 V8.4", stroke="#2B1D00", w=1.7)
    c.ell(7, 10.5, 0.95, fill="#2B1D00")


def cross(c, s=10, w=3.0):
    c.path(f"M1.5,1.5 L{s - 1.5},{s - 1.5} M{s - 1.5},1.5 L1.5,{s - 1.5}", stroke="#7E1204", w=w + 1.4)
    c.path(f"M1.5,1.5 L{s - 1.5},{s - 1.5} M{s - 1.5},1.5 L1.5,{s - 1.5}", stroke="#F0452A", w=w)


# --- Ordner -------------------------------------------------------------------------------------

def folder_back(c, col):
    c.shadow(25, 42, 21, 3.6)
    c.path("M4.5,37.5 V11.5 Q4.5,9.5 6.5,9.5 H16.2 Q17.6,9.5 18.4,10.8 L20,13.5 H39.5 Q41.5,13.5 41.5,15.5 V37.5 Z",
           c.lin(((0, col[1]), (1, col[3]))), col[4], 1.2)
    c.path("M6,13 V12 Q6,11 7,11 H16 L18.6,15 H39 Q40,15 40,16", stroke=col[0], w=1, op=0.9)


def folder_front(c, col):
    c.path("M4.5,20.5 Q4.5,18.5 6.5,18.5 H41.5 Q43.5,18.5 43.5,20.5 V38.5 Q43.5,40.5 41.5,40.5 H6.5 Q4.5,40.5 4.5,38.5 Z",
           c.lin(((0, col[0]), (0.18, col[1]), (1, col[2])), 0.35, 1), col[4], 1.2)
    c.path("M5.9,37.5 V21 Q5.9,19.9 7,19.9 H41", stroke=WHITE, w=1.1, op=0.8)
    c.path("M8,39.1 H41 Q42.1,39.1 42.1,38 V23", stroke=col[3], w=1, op=0.55)


def tilt(c, draw):
    """Leicht schräg von oben links gesehen, wie die XP-Ordner."""
    c.group("matrix(0.985,-0.055,0.02,0.985,0,1.6)", draw)


def folder(c, col=YELLOW_FOLDER, inside=None, badge=None):
    def draw(c):
        folder_back(c, col)
        if inside:
            inside(c)
        folder_front(c, col)
    tilt(c, draw)
    if badge:
        badge(c)


def folder_open(c, col=YELLOW_FOLDER):
    def draw(c):
        folder_back(c, col)
        c.path("M8,17 H38 V36 H8 Z", c.lin(PAPER), "#8FA0BF", 0.8)
        c.path("M4.5,38.5 L10.6,22.6 Q11.3,20.8 13.2,20.8 H45 Q47,20.8 46.3,22.6 L40.6,38.8 Q40,40.5 38,40.5 H6 Q4,40.5 4.5,38.5 Z",
               c.lin(((0, col[0]), (0.2, col[1]), (1, col[2])), 0.35, 1), col[4], 1.2)
        c.path("M6.2,37.6 L11.8,23.2 Q12.2,22.2 13.4,22.2 H44.6", stroke=WHITE, w=1.1, op=0.8)
    tilt(c, draw)


def folder16(c, col=YELLOW_FOLDER, badge=None, front=True):
    c.path("M1.5,13 V3.5 Q1.5,2.5 2.5,2.5 H6 L7.5,4.5 H13.5 Q14.5,4.5 14.5,5.5 V13 Z", c.lin(((0, col[1]), (1, col[3]))), col[4], 1)
    c.path("M1.5,6.5 H14.5 V12.5 Q14.5,13.5 13.5,13.5 H2.5 Q1.5,13.5 1.5,12.5 Z",
           c.lin(((0, col[0]), (0.25, col[1]), (1, col[2]))), col[4], 1)
    c.path("M2.5,12.5 V7.5 H13.5", stroke=WHITE, w=0.9, op=0.75, cap="butt")
    if badge:
        badge(c)


def folder_open16(c, col=YELLOW_FOLDER):
    c.path("M1.5,13 V3.5 Q1.5,2.5 2.5,2.5 H6 L7.5,4.5 H12.5 Q13.5,4.5 13.5,5.5 V13 Z", c.lin(((0, col[1]), (1, col[3]))), col[4], 1)
    c.path("M1.7,13.5 L4,7.5 H15.4 L13.3,13.5 Z", c.lin(((0, col[0]), (0.25, col[1]), (1, col[2]))), col[4], 1)


def hue(name):
    """Ordnerfarben, die Dolphin zum Einfärben anbietet."""
    base = {"red": "#E2452F", "blue": "#3F86E6", "green": "#4DB23C", "cyan": "#2FB4C8", "violet": "#8A5BD0",
            "magenta": "#CF4BA6", "orange": "#F08A24", "brown": "#A5713D", "grey": "#9AA1AC", "black": "#4A4E57"}[name]

    def m(t, to):
        a = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
        b = [int(to[i:i + 2], 16) for i in (1, 3, 5)]
        return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))
    return (m(0.72, WHITE), m(0.42, WHITE), base, m(0.22, "#000000"), m(0.52, "#000000"))


def at(x, y, draw, k=1.0, turn=0, **kw):
    """Baustein an eine Stelle setzen (für inside/badge)."""
    t = f"translate({x},{y})" + (f" rotate({turn})" if turn else "") + (f" scale({k})" if k != 1 else "")
    return lambda c: c.group(t, draw, **kw)


def both(*draws):
    def run(c):
        for d in draws:
            d(c)
    return run


def download_badge(c):
    arrow(c, GREEN, "#14590F", 90, 20)


def star_badge(c):
    c.path(star(9, 9.4, 9, 0.46), c.lin((("0", "#FFF7B0"), ("0.5", "#FF9F1C"), ("1", "#E2570A"))), "#7A2E02", 1.2)


def plus_badge(c):
    c.path(star(9, 9, 9, 0.5, 8), c.lin(((0, "#FFF9C4"), (1, "#FFC32B"))), "#B97608", 0.9)


# --- Orte ---------------------------------------------------------------------------------------

def trash_body(c, full):
    c.shadow(25, 43, 17, 3.4)
    glass = c.lin((("0", "#F6FBFF"), ("0.35", "#C9DDEE"), ("0.7", "#E9F3FB"), ("1", "#9DB6CC")), 1, 0)
    c.path("M9,11 L13.4,41 Q24,45.6 34.6,41 L39,11 Z", glass, "#5C7690", 1.2)
    if full:
        c.path("M11,15 L13.6,7.5 L21,4 L26.5,8 L33,4.6 L37,10.4 L36.6,16 Z", c.lin(PAPER, 1, 1), "#7488A4", 1)
        c.path("M13.6,7.5 L20,11.4 L21,4 M26.5,8 L24.6,13 L33,4.6 M24.6,13 L36,11", stroke="#A6B7CF", w=1)
        c.path("M14,20 L22,17 L26,24 L18,28 Z M26,19 L34,17 L33.4,27 L27,28.6 Z", "#F4F8FD", "#9FB3CC", 0.8, 0.85)
    else:
        c.ell(24, 11, 15, 4.6, c.lin((("0", "#7E97B0"), ("1", "#CFE0EE"))), "#5C7690", 1.2)
    c.path("M9,11 Q9,15.8 24,15.8 T39,11", stroke="#5C7690", w=1.2)
    c.path("M9.6,12.6 Q12,17 24,17.1 T38.4,12.6", stroke=WHITE, w=1.1, op=0.9)
    c.path("M15.4,18.5 L18,39.6 M32.6,18.5 L30,39.6", stroke=WHITE, w=1.6, op=0.65)
    # Kreislauf aus drei Pfeilen (allgemeines Recycling-Zeichen, eigene Zeichnung)
    for turn in (0, 120, 240):
        c.group(f"translate(24,29.6) rotate({turn})", lambda c: c.path(
            "M-5.6,-2.2 L-2.4,-7.4 Q-1.8,-8.4 -0.6,-8.4 L2.2,-8.4 L3.8,-5.7 L5.6,-6.7 L4.3,-1.9 L-0.5,-3.2 L1.2,-4.2 "
            "L0.2,-5.8 L-2.8,-0.6 Z", c.lin(GREEN), "#1C6A1A", 0.7))


def trash16(c, full):
    if full:
        c.path("M3.4,5 L4.4,2.2 L7,1 L9,2.4 L11.4,1.4 L12.8,5 Z", "#F7FAFF", "#7488A4", 0.9)
    c.path("M2.6,4.5 L4,14 Q8,15.6 12,14 L13.4,4.5 Z",
           c.lin((("0", "#F6FBFF"), ("0.4", "#C3D8EA"), ("0.7", "#E9F3FB"), ("1", "#9DB6CC")), 1, 0), "#5C7690", 1)
    if not full:
        c.ell(8, 4.3, 5.4, 1.7, c.lin((("0", "#7E97B0"), ("1", "#CFE0EE"))), "#5C7690", 1)
    c.path("M5.6,11.3 L8,7.2 L10.4,11.3 Z", stroke="#2E9A2A", w=1.6)


def home(c):
    c.shadow(24, 42.5, 20, 3.4)
    c.rect(33, 7.5, 5, 10, c.lin((("0", "#E08A66"), ("1", "#A4492A"))), "#6E2E18", 1)
    c.path("M9.5,22 L24,8.5 L38.5,22 V41 H9.5 Z", c.lin((("0", "#FFFDF2"), ("1", "#E2D6B4"))), "#7A6A45", 1.2)
    c.path("M3.8,24.4 L24,5.4 L44.2,24.4 L40.9,27.4 L24,11.6 L7.1,27.4 Z", c.lin((("0", "#F0805E"), ("1", "#B8361A"))), "#711D0A", 1.2)
    c.path("M6.2,24.4 L24,7.7 L41.8,24.4", stroke="#FFC9B4", w=1, op=0.9)
    c.rect(20, 27.5, 8.4, 13.5, c.lin((("0", "#A9713C"), ("1", "#6C3F17"))), "#472808", 1, 0.6)
    c.ell(26.4, 34.6, 0.9, fill="#FFE08A")
    for x in (12.4, 31):
        c.rect(x, 27.8, 5.4, 6.6, c.lin(SCREEN, 1, 1), WHITE, 1.2)


def home16(c):
    c.rect(11, 2.5, 2, 4, "#C2583A", "#6E2E18", 0.8)
    c.path("M3.5,8 L8,3.6 L12.5,8 V14 H3.5 Z", "#FBF4DC", "#7A6A45", 1)
    c.path("M1.4,8.6 L8,2 L14.6,8.6", stroke="#711D0A", w=2.7)
    c.path("M1.6,8.4 L8,2 L14.4,8.4", stroke="#E05F3C", w=1.4)
    c.rect(6.8, 9.5, 2.6, 4.5, "#8A5527", "#472808", 0.7)


def desktop(c):
    c.shadow(24, 42.5, 20, 3.4)
    c.rect(4, 8, 40, 30, c.lin((("0", "#5FA8F5"), ("0.62", "#CFE8FF"), ("1", "#CFE8FF"))), INK, 1.3, 1.6)
    c.path("M4.7,29 Q16,19.6 28,25 T43.4,24 V33.4 H4.7 Z", c.lin((("0", "#8AD250"), ("1", "#3C9A2C"))))
    c.path("M10,14.4 Q13,11.2 16,13.4 Q20,11.8 21,15 Q15,17.4 10,14.4 Z", WHITE, op=0.9)
    c.rect(4.6, 33, 38.8, 4.4, c.lin((("0", "#5E9BFA"), ("0.4", "#2A63DA"), ("1", "#1A47B0"))))
    c.path("M4.6,33 H13 Q15.4,35 14,37.4 H4.6 Z", c.lin((("0", "#7CCB62"), ("1", "#2F8A25"))))
    c.rect(8.6, 20, 9, 7, WHITE, INK, 0.9)
    c.rect(8.6, 20, 9, 2.2, "#2A63DA", INK, 0.9)


def desktop16(c):
    c.rect(1.5, 2.5, 13, 11, c.lin((("0", "#5FA8F5"), ("0.6", "#CFE8FF"), ("1", "#CFE8FF"))), INK, 1)
    c.path("M2,9.5 Q6,6.4 9.6,8.4 T14,8 V11.4 H2 Z", "#5DB53B")
    c.rect(2, 11, 12, 2, "#2A63DA")
    c.rect(2, 11, 3.4, 2, "#46B53A")


def net_folder16(c):
    folder16(c)
    c.group("translate(7,6.6) scale(0.4)", globe)


def neighbours(c):
    """Zwei Rechner, wie in der Netzwerkumgebung."""
    c.shadow(24, 42.5, 20, 3.2)
    c.group("translate(20,4) scale(0.8)", monitor)
    c.group("translate(4,16.5) scale(0.86)", monitor)


def neighbours_globe(c):
    neighbours(c)
    c.group("translate(27,25) scale(0.9)", globe)


def server(c):
    c.shadow(24, 43, 17, 3)
    c.path("M12,8 L17,4.5 H37 V38.5 L32,42 H12 Z", c.lin(CASE, 1, 0.3), INK, 1.2)
    c.path("M12,8 H32 V42 H12 Z", c.lin(CASE, 0.3, 1), INK, 1.2)
    c.path("M32,8 L37,4.5", stroke=INK, w=1.2)
    for y in (11.5, 18):
        c.rect(14.5, y, 15, 4.6, c.lin(METAL), "#6B7386", 0.9, 0.5)
        c.path(f"M16.5,{y + 2.3} H24", stroke="#5B6478", w=1)
        c.ell(27.4, y + 2.3, 0.9, fill="#4CC53B")
    c.path("M15,28 H29 M15,31 H29 M15,34 H29 M15,37 H29", stroke="#8F8B78", w=1.2, cap="butt")


# --- Geräte -------------------------------------------------------------------------------------

def computer(c):
    c.shadow(24, 43, 21, 3.4)
    # Tower rechts, Monitor davor, Tastatur
    c.path("M34,9 L37,6.4 H45 V36 L42,38.6 H34 Z", c.lin(CASE, 1, 0.3), INK, 1.2)
    c.rect(34, 9, 8, 29.6, c.lin(CASE, 0.3, 1), INK, 1.2)
    c.path("M35.8,12.6 H40.4 M35.8,15.4 H40.4", stroke="#6B7386", w=1.5, cap="butt")
    c.ell(38, 20.6, 1.4, fill=c.lin(GREEN), stroke="#1C6A1A", w=0.6)
    c.group("translate(3,5.5)", monitor)
    c.path("M5,37 H33 L36,42.6 H2.4 Z", c.lin(CASE), INK, 1.1)
    c.path("M7,38.9 H31.4 M6,40.8 H32.6", stroke="#9A9684", w=1, cap="butt")


def computer16(c):
    c.rect(1.5, 1.5, 11, 8.4, c.lin(CASE), INK, 1, 1)
    c.rect(3, 3, 8, 5, c.lin(SCREEN, 0.5, 1), "#274C8F", 0.6)
    c.path("M5,10 H9 V11.6 H5 Z", "#D8D5C6", INK, 0.8)
    c.path("M1,14.5 L2.4,11.6 H11.6 L13,14.5 Z", c.lin(CASE), INK, 0.9)
    c.rect(12.5, 4.5, 2.6, 9.4, c.lin(CASE), INK, 0.9)


def drive(c, extra=None):
    """Laufwerk: flacher Kasten, schräg von oben."""
    c.shadow(24, 39.5, 21, 3.6)
    c.path("M4,25 L11,14.5 H37 L44,25 Z", c.lin((("0", "#F4F5F8"), ("1", "#C6CBD6")), 0.4, 1), INK, 1.2)
    c.path("M4,25 H44 V36 Q44,37.5 42.5,37.5 H5.5 Q4,37.5 4,36 Z", c.lin(METAL), INK, 1.2)
    c.path("M5.4,26.4 H42.6", stroke=WHITE, w=1.1, op=0.9)
    if extra:
        extra(c)


def hdd_front(c):
    c.path("M8,31.5 H25", stroke="#6B7386", w=2)
    c.path("M8,32.6 H25", stroke=WHITE, w=0.8, op=0.8)
    c.ell(38, 31.4, 1.8, fill=c.lin(GREEN), stroke="#1C6A1A", w=0.7)


def usb_front(c):
    hdd_front(c)
    c.group("translate(25,2)", lambda c: (
        c.path("M4,17 V14 Q4,11.4 7,11.4 H10 Q13,11.4 13,8.6 V6", stroke="#2B3242", w=2.4),
        c.rect(9.6, 0.6, 6.8, 6, c.lin(METAL), INK, 1, 0.6),
        c.path("M11.4,2.8 H12.4 M13.8,2.8 H14.8", stroke="#3A4254", w=1.3, cap="butt")))


def disc(c, cx=24, cy=24, r=18, flat=1.0):
    """CD mit Schimmer."""
    c.ell(cx, cy, r, r * flat, c.lin((("0", "#FDFEFF"), ("0.3", "#C9D3E4"), ("0.5", "#F5F8FC"), ("0.7", "#B5C2D8"), ("1", "#EEF2F8")), 1, 1),
          "#5B6880", 1.2)
    y = flat
    c.path(poly([(cx, cy), (cx + r * 0.95, cy - r * 0.2 * y), (cx + r * 0.78, cy - r * 0.58 * y)]), "#8FE0B8", op=0.55)
    c.path(poly([(cx, cy), (cx + r * 0.78, cy - r * 0.58 * y), (cx + r * 0.5, cy - r * 0.84 * y)]), "#9FC4FF", op=0.65)
    c.path(poly([(cx, cy), (cx - r * 0.95, cy + r * 0.2 * y), (cx - r * 0.78, cy + r * 0.58 * y)]), "#FFC79A", op=0.55)
    c.path(poly([(cx, cy), (cx - r * 0.78, cy + r * 0.58 * y), (cx - r * 0.5, cy + r * 0.84 * y)]), "#E3A6EE", op=0.55)
    c.ell(cx, cy, r * 0.34, r * 0.34 * flat, "#E3E9F2", "#8592AA", 0.9)
    c.ell(cx, cy, r * 0.15, r * 0.15 * flat, "#FFFFFF", "#5B6880", 1)


def optical(c):
    drive(c, lambda c: (c.rect(8, 28.6, 32, 5, c.lin((("0", "#9AA2B2"), ("1", "#DDE1E8"))), "#5B6478", 0.9, 0.6),
                        c.rect(33, 30.2, 4.6, 1.8, "#4CC53B", "#1C6A1A", 0.5)))
    disc(c, 24, 15, 15.5, 0.62)


def drive16(c, light="#4CC53B"):
    c.path("M1.5,8.5 L4,4.5 H12 L14.5,8.5 Z", c.lin((("0", "#F4F5F8"), ("1", "#C6CBD6"))), INK, 1)
    c.path("M1.5,8.5 H14.5 V12.5 H1.5 Z", c.lin(METAL), INK, 1)
    c.path("M3.4,10.6 H8.6", stroke="#5B6478", w=1.1, cap="butt")
    c.ell(12.2, 10.6, 0.9, fill=light)


def optical16(c):
    c.path("M1.5,9.5 H14.5 V14 H1.5 Z", c.lin(METAL), INK, 1)
    c.path("M3.4,11.8 H8.6", stroke="#5B6478", w=1.1, cap="butt")
    disc(c, 8, 5.4, 6, 0.72)


def usb16(c):
    drive16(c)
    c.path("M11.5,4.4 V2.6", stroke="#2B3242", w=1.4)
    c.rect(9.9, 0.6, 3.2, 2.4, "#DDE1E8", INK, 0.8)


def floppy(c):
    c.shadow(24, 43, 18, 3)
    c.path("M7,7 H37.5 L41,10.5 V41 H7 Z", c.lin((("0", "#5F7FC8"), ("1", "#2B4690")), 0.4, 1), "#1B2D60", 1.3)
    c.path("M8.6,40 V8.6 H37", stroke="#A9C0F2", w=1.1, op=0.8)
    c.rect(14, 7, 18, 12, c.lin(METAL, 1, 0.4), "#4E5870", 1)
    c.rect(25.4, 9, 4, 8, "#33415E")
    c.rect(11.5, 23.5, 25, 17.5, c.lin(PAPER), "#4E5870", 1)
    c.path("M14,28 H34 M14,32 H34 M14,36 H34", stroke="#D46A5A", w=1.1, cap="butt")


def flash(c):
    c.shadow(24, 43, 14, 3)
    c.path("M12,6 H30 L37,13 V41.5 H12 Z", c.lin((("0", "#6D7FA6"), ("1", "#2B3A5E")), 0.4, 1), "#1B2540", 1.3)
    for x in (15, 19, 23, 27):
        c.rect(x, 8.4, 2.6, 7, c.lin(AMBER), "#8A5A0A", 0.6)
    c.rect(15, 20, 19, 17, c.lin(PAPER), "#4E5870", 1)
    c.rect(15, 20, 19, 5, "#3F86E6")


def printer(c):
    c.shadow(24, 42, 20, 3.2)
    c.path("M13,19 L16,4.5 H35 L33.6,19 Z", c.lin(PAPER, 1, 1), INK, 1.1)
    c.path("M18.6,8.6 H31.4 M18,12 H30.8", stroke="#8FA6D0", w=1.3, cap="butt")
    c.path("M4.5,25 L10,17.5 H38 L43.5,25 Z", c.lin((("0", "#FFFFFF"), ("1", "#D5D3C6"))), INK, 1.2)
    c.path("M14.4,20.4 H33.6", stroke="#4E5666", w=2.2)
    c.path("M4.5,25 H43.5 V37 Q43.5,38.5 42,38.5 H6 Q4.5,38.5 4.5,37 Z", c.lin(CASE), INK, 1.2)
    c.path("M11,32.4 H37 L40,42 H8 Z", c.lin(PAPER), INK, 1.1)
    c.path("M13.6,36 H34.4 M12.8,38.8 H35.2", stroke="#8FA6D0", w=1.2, cap="butt")
    c.ell(38.6, 28.6, 1.4, fill="#4CC53B", stroke="#1C6A1A", w=0.6)


def printer16(c):
    c.path("M4.5,6 V1.5 H11.5 V6 Z", "#FFFFFF", INK, 1)
    c.path("M1.5,6.5 H14.5 V12 H1.5 Z", c.lin(CASE), INK, 1)
    c.path("M4,10 H12 V14.5 H4 Z", "#FFFFFF", INK, 1)
    c.path("M5.6,12.2 H10.4", stroke="#8FA6D0", w=1, cap="butt")
    c.ell(12.5, 8.4, 0.8, fill="#3DA32F")


# --- Programme ----------------------------------------------------------------------------------

def control_panel(c):
    c.shadow(24, 42.5, 20, 3.4)
    c.path("M5,10 Q5,8 7,8 H37 Q39,8 39,10 V34 Q39,36 37,36 H7 Q5,36 5,34 Z", c.lin((("0", "#EAF3FF"), ("1", "#8FB6EE"))), "#2B4C8F", 1.2)
    c.rect(5, 8, 34, 5.6, c.lin((("0", "#5E9BFA"), ("1", "#1F52B8"))), "#2B4C8F", 1.2, 1)
    for y, x in ((18, 14), (23.4, 24), (28.8, 18)):
        c.path(f"M9.5,{y} H30", stroke="#5B7FBE", w=1.6)
        c.rect(x, y - 2.2, 3.8, 4.4, c.lin(METAL), INK, 0.9, 0.6)
    c.path(gear_path(34.5, 32.5, 11), c.rad((("0", "#FFF3B8"), ("0.6", "#F3B832"), ("1", "#C77F0C"))), "#7A4C05", 1.1)
    c.ell(34.5, 32.5, 4, fill="#DDE9FB", stroke="#7A4C05", w=1.1)


def run_window(c):
    c.shadow(24, 41.5, 20, 3.2)
    c.rect(4, 8.5, 34, 26, c.lin((("0", "#FFFFFF"), ("1", "#E4E7F0"))), INK, 1.2, 1.8)
    c.path("M4,15 V10.3 Q4,8.5 5.8,8.5 H36.2 Q38,8.5 38,10.3 V15 Z", c.lin((("0", "#5E9BFA"), ("0.4", "#2A63DA"), ("1", "#1A47B0"))), INK, 1.2)
    c.rect(32.6, 10, 3.6, 3.4, "#E1492C", WHITE, 0.7, 0.6)
    c.rect(8, 21, 26, 6, WHITE, "#7F9DB9", 1)
    c.path("M10.4,24 H18", stroke="#33415E", w=1.5, cap="butt")
    c.group("translate(22,19.5)", arrow, stops=GREEN, edge="#14590F", size=23)


def help_ball(c):
    c.shadow(24, 43.5, 16, 3)
    c.ell(24, 23, 18.6, fill=c.rad((("0", "#D9EBFF"), ("0.4", "#5B95EC"), ("1", "#123B94")), 0.38, 0.28, 0.75), stroke="#12327A", w=1.3)
    c.ell(24, 23, 16.6, stroke="#BFDCFF", w=1.2, op=0.7)
    c.path("M17,18.4 Q17,11.6 24.2,11.6 T31.2,17.8 Q31.2,21.4 27.4,23.6 Q24.4,25.4 24.4,28.6", stroke="#12327A", w=6.4)
    c.path("M17,18.4 Q17,11.6 24.2,11.6 T31.2,17.8 Q31.2,21.4 27.4,23.6 Q24.4,25.4 24.4,28.6", stroke=WHITE, w=4.2)
    c.ell(24.4, 34.6, 3.1, fill=WHITE, stroke="#12327A", w=1)
    c.path("M10,17 Q13,8.6 22,7", stroke=WHITE, w=2, op=0.6)


def search(c):
    c.shadow(25, 42.5, 18, 3.2)
    c.group("translate(6,5)", sheet, w=25, h=33, fold=7, lines=7)
    c.group("translate(15,13) scale(1.14)", lens)


def web(c):
    c.shadow(24, 43.5, 16, 3)
    c.group("translate(5.5,4.5) scale(1.68)", globe)
    c.path("M3.4,31 Q1.6,36.6 9,35 Q22,31.6 34,20 Q45,9 41.6,6.4 Q39.6,5 34.4,8", stroke="#8A5A0A", w=4.4)
    c.path("M3.4,31 Q1.6,36.6 9,35 Q22,31.6 34,20 Q45,9 41.6,6.4 Q39.6,5 34.4,8", stroke="#FFD257", w=2.4)


def mail(c):
    c.shadow(24, 40.5, 20, 3.2)
    c.path("M10,24 V6.5 H38 V24 Z", c.lin(PAPER), INK, 1.1)
    c.path("M14,11 H34 M14,14.6 H34 M14,18.2 H28", stroke="#8FA6D0", w=1.4, cap="butt")
    c.path("M4.5,16.5 L10,13 V22 L24,30 L38,22 V13 L43.5,16.5 V38 H4.5 Z", c.lin((("0", "#E9F2FF"), ("1", "#9DBFF0"))), INK, 1.2)
    c.path("M4.5,38 L20,27.4 M43.5,38 L28,27.4", stroke="#5B7FBE", w=1.2)
    c.path("M4.5,17 L22,28.6 Q24,29.8 26,28.6 L43.5,17", stroke=INK, w=1.2)


def explorer(c):
    folder(c)
    c.group("translate(20,18) scale(1.02)", lens)


def terminal(c):
    c.shadow(24, 41, 20, 3.2)
    c.rect(4, 7.5, 40, 31, "#0B0D12", INK, 1.2, 1.8)
    c.path("M4,14 V9.3 Q4,7.5 5.8,7.5 H42.2 Q44,7.5 44,9.3 V14 Z", c.lin((("0", "#5E9BFA"), ("0.4", "#2A63DA"), ("1", "#1A47B0"))), INK, 1.2)
    c.rect(38.4, 9, 3.6, 3.4, "#E1492C", WHITE, 0.7, 0.6)
    c.path("M9,19.4 L13.4,23 L9,26.6 M15.6,27.4 H22", stroke="#E8ECF4", w=2)
    c.path("M9,32.6 H28", stroke="#7C8698", w=1.7, cap="butt")


def notepad(c):
    c.shadow(24, 43, 17, 3.2)
    c.path("M9,8 H37 L39,41 H7 Z", c.lin((("0", "#6FA6F0"), ("1", "#2558BC"))), INK, 1.2)
    c.path("M11,10 H35.4 L36.8,38 H9.4 Z", c.lin(PAPER), "#7488A4", 0.9)
    c.path("M13.4,17 H33.6 M13.2,21 H34 M13,25 H34.4 M12.8,29 H27 M12.6,33 H34.6", stroke="#8FA6D0", w=1.4, cap="butt")
    for x in (12, 16.8, 21.6, 26.4, 31.2):
        c.rect(x, 5.4, 2.4, 7, c.lin(METAL), "#4E5870", 0.8, 1.1)


def calculator(c):
    c.shadow(24, 43, 16, 3.2)
    c.rect(9, 5, 30, 37, c.lin((("0", "#F3F6FC"), ("1", "#A9B6D0")), 0.4, 1), INK, 1.3, 2.4)
    c.rect(12.5, 8.6, 23, 7.4, c.lin((("0", "#CDE6C0"), ("1", "#EAF7E2"))), "#4E5870", 1, 0.6)
    c.path("M29,10.6 V14 M32.4,10.6 V14", stroke="#33415E", w=1.7, cap="butt")
    for r in range(4):
        for k in range(4):
            col = RED if k == 3 and r == 0 else BLUE if k == 3 else (("0", "#FFFFFF"), ("1", "#C9D3E6"))
            c.rect(12.6 + k * 6, 19 + r * 5.6, 4.6, 4.2, c.lin(col), "#4E5870", 0.8, 0.7)


# --- Sitzung ------------------------------------------------------------------------------------

def button(c, stops, edge):
    c.rect(3.5, 3.5, 41, 41, c.lin(stops, 0.4, 1), edge, 1.4, 6)
    c.rect(5.4, 5.4, 37.2, 37.2, stroke=WHITE, sw=1.4, r=4.6, op=0.6)
    c.path("M7,20 V11 Q7,7 11,7 H37 Q41,7 41,11 V16 Q24,14 7,20 Z", WHITE, op=0.22)


def shutdown(c):
    button(c, RED, "#7E1204")
    c.path("M17,15.6 A12,12 0 1 0 31,15.6", stroke=WHITE, w=4.4)
    c.path("M24,10.4 V23", stroke=WHITE, w=4.4)


def suspend(c, stops=AMBER, edge="#8A5A0A", blocked=False):
    button(c, stops, edge)
    c.path("M17,15.6 A12,12 0 1 0 31,15.6", stroke=WHITE, w=4.4)
    c.path("M24,10.4 V23", stroke=WHITE, w=4.4)
    if blocked:
        c.group("translate(24,24)", cross, s=24, w=5)


def reboot(c):
    button(c, GREEN, "#14590F")
    c.path("M34.6,17.2 A12.4,12.4 0 1 0 36.4,25.6", stroke=WHITE, w=4.4)
    c.path("M37.4,10 V20.4 H27 Z", WHITE)


def key(c, color=WHITE, w=4.0):
    c.ell(18, 18, 6.4, stroke=color, w=w)
    c.path("M22.8,22.8 L35.4,35.4 M30,30 L34,26 M35,35 L38,32", stroke=color, w=w)


def logout(c):
    button(c, (("0", "#FFD98A"), ("0.5", "#F39A2B"), ("1", "#C2620A")), "#7C3C02")
    key(c)


def lock(c):
    c.shadow(24, 43, 16, 3.2)
    c.path("M14.5,24 V16 Q14.5,6.5 24,6.5 T33.5,16 V24", stroke="#4E5666", w=7)
    c.path("M14.5,24 V16 Q14.5,6.5 24,6.5 T33.5,16 V24", stroke="#D5DAE4", w=4)
    c.rect(8.5, 21, 31, 21, c.lin(AMBER, 0.4, 1), "#8A5A0A", 1.3, 3)
    c.path("M10.4,39 V24 Q10.4,22.6 12,22.6 H37", stroke=WHITE, w=1.2, op=0.7)
    c.ell(24, 29.4, 3, fill="#5E3B05")
    c.path("M24,30 V36", stroke="#5E3B05", w=3)


def switch_user(c):
    person(c, 15, 7, BLUE, "#1B3C86", 0.94)
    person(c, 1.5, 11, GREEN, "#14590F", 0.94)


def person(c, x, y, stops, edge, k=1.0):
    def draw(c):
        c.path("M2,33 Q2,19 15,19 T28,33 Q15,37 2,33 Z", c.lin(stops), edge, 1.2)
        c.ell(15, 10.6, 8, 8.8, c.rad((("0", "#FFEFD9"), ("1", "#E8B27A"))), "#8A5527", 1.2)
        c.path("M7,10 Q6.6,1.4 15,1.4 T23,10 Q19,5.6 15,6.4 T7,10 Z", c.lin((("0", "#A9713C"), ("1", "#5E3512"))), "#472808", 1)
    c.group(f"translate({x},{y}) scale({k})", draw)


# --- Aktionen -----------------------------------------------------------------------------------

def round_arrow(c, angle, stops=GREEN, edge="#14590F"):
    """Grüner Knopf mit weißem Pfeil (Zurück/Vorwärts)."""
    c.shadow(24, 44, 15, 2.6)
    c.ell(24, 23.5, 19, fill=c.rad((("0", stops[0][1]), ("0.5", stops[1][1]), ("1", stops[2][1])), 0.36, 0.26, 0.8), stroke=edge, w=1.4)
    c.ell(24, 23.5, 17, stroke=WHITE, w=1.2, op=0.5)
    c.path("M9.4,20 Q12,8.4 24,8 T38.6,20 Q24,14 9.4,20 Z", WHITE, op=0.3)
    c.body.append(f'<g transform="translate(24,23.5) rotate({angle})">')
    c.path("M-10,0 H8 M1,-8 L9,0 L1,8", stroke=edge, w=6.6)
    c.path("M-10,0 H8 M1,-8 L9,0 L1,8", stroke=WHITE, w=4.6)
    c.body.append("</g>")


def go_up(c):
    folder(c)
    c.group("translate(18,14)", arrow, stops=GREEN, edge="#14590F", angle=-90, size=26)


def go_up16(c):
    folder16(c)
    c.group("translate(6,4.4) scale(0.5)", arrow, stops=GREEN, edge="#14590F", angle=-90, size=20)


def refresh(c):
    c.group("translate(8,4)", sheet, w=32, h=39, fold=9)
    for turn in (0, 180):
        c.body.append(f'<g transform="translate(23.6,26) rotate({turn})">')
        c.path("M-10,-1 A10,10 0 0 1 5.6,-8.4 L8,-11.6 L10.6,-1.6 L0.4,-2.4 L3,-5.4 A6,6 0 0 0 -5.6,-1 Z", c.lin(GREEN), "#14590F", 1.1)
        c.body.append("</g>")


def stop(c):
    c.group("translate(8,4)", sheet, w=32, h=39, fold=9)
    c.group("translate(12.6,15.4)", cross, s=22, w=5)


def recent(c):
    c.shadow(24, 42.5, 18, 3.2)
    c.group("translate(12,4)", sheet, w=24, h=31, fold=7, lines=6)
    c.group("translate(6,10)", sheet, w=24, h=31, fold=7, lines=6)
    clock(c, 34, 32.4, 10.6)


def clock(c, cx, cy, r):
    c.ell(cx, cy, r, fill=c.rad((("0", "#FFFFFF"), ("1", "#CBDDF5"))), stroke="#2B4C8F", w=2.2)
    for i in range(12):
        a = math.radians(i * 30)
        c.path(f"M{cx + r * 0.72 * math.cos(a):.2f},{cy + r * 0.72 * math.sin(a):.2f} "
               f"L{cx + r * 0.8 * math.cos(a):.2f},{cy + r * 0.8 * math.sin(a):.2f}", stroke="#5B7FBE", w=1)
    c.path(f"M{cx},{cy} V{cy - r * 0.6:g} M{cx},{cy} L{cx + r * 0.42:g},{cy + r * 0.22:g}", stroke="#B5250C", w=1.7)


def cut(c):
    for k in (1, -1):
        c.body.append(f'<g transform="translate(24,0) scale({k},1)">')
        c.path("M-9.4,4 Q-11.6,8.6 -8.4,13.4 L3.4,29 L6.6,26 Z", c.lin(METAL, 1, 0.5), "#4E5870", 1.1)
        c.body.append("</g>")
    for x in (13.6, 34.4):
        c.ell(x, 36, 5.4, 6.2, stroke="#12327A", w=5)
        c.ell(x, 36, 5.4, 6.2, stroke="#4C86E4", w=3)
    c.path("M18,31 L22.6,25.6 M30,31 L25.4,25.6", stroke="#12327A", w=4)
    c.path("M18,31 L22.6,25.6 M30,31 L25.4,25.6", stroke="#4C86E4", w=2.2)
    c.ell(24, 23.6, 1.3, fill="#4E5870")


def copy(c):
    c.shadow(25, 42.5, 18, 3)
    c.group("translate(5,4)", sheet, w=24, h=30, fold=7, lines=6)
    c.group("translate(18,12)", sheet, w=24, h=30, fold=7, lines=6)


def paste(c):
    c.shadow(25, 43, 18, 3)
    c.rect(6, 7, 30, 35, c.lin((("0", "#D9A25C"), ("1", "#9A5E1E")), 0.4, 1), "#5E3512", 1.3, 2.4)
    c.path("M14,10.6 V7 Q14,5.6 15.6,5.6 H17.6 Q18,2.6 21,2.6 T24.4,5.6 H26.4 Q28,5.6 28,7 V10.6 Z", c.lin(METAL), "#4E5870", 1.1)
    c.group("translate(17,14)", sheet, w=24, h=28, fold=7, lines=5)


def delete(c):
    c.group("translate(6,6)", cross, s=36, w=7)


def undo(c, flip=False):
    c.body.append(f'<g transform="translate({48 if flip else 0},0) scale({-1 if flip else 1},1)">')
    c.path("M5,19 L18.6,6 V13.4 Q41,12.4 42.4,36 Q42.4,39.4 40.4,41 Q38,25.6 18.6,25 V32 Z", c.lin(BLUE), "#1B3C86", 1.4)
    c.path("M8,19 L17,10.4 V15 Q33,14 38.4,25", stroke=WHITE, w=1.2, op=0.7)
    c.body.append("</g>")


def doc_new(c):
    c.shadow(24, 43.5, 16, 2.8)
    c.group("translate(9,4)", sheet, w=28, h=38, fold=9)
    c.group("translate(27,4)", plus_badge)


def doc_props(c):
    c.shadow(24, 43.5, 16, 2.8)
    c.group("translate(8,4)", sheet, w=28, h=38, fold=9, lines=8)
    c.path("M22,34 L18.6,30.6 L20.6,28.4 L23.6,31 L38,15 L41.4,18.2 L24.6,36 Z", c.lin(RED), "#7E1204", 1)


def folder_new(c):
    folder(c)
    c.group("translate(27,5)", plus_badge)


def folder_new16(c):
    folder16(c)
    c.path(star(12, 4.4, 4, 0.45, 8), "#FFE45C", "#B97608", 0.7)


# --- Dateitypen ---------------------------------------------------------------------------------

def page(c, lines=0, over=None):
    c.shadow(24, 44, 16, 2.6)
    c.group("translate(9,3.5)", sheet, w=30, h=39, fold=9, lines=lines)
    if over:
        over(c)


def page16(c, over=None, lines=False):
    c.path("M2.5,1.5 H9.5 L13.5,5.5 V14.5 H2.5 Z", c.lin(PAPER, 1, 1), INK, 1)
    c.path("M9.5,1.5 V5.5 H13.5 Z", "#B9CBEB", INK, 0.9)
    if lines:
        c.path("M4.5,7 H11.5 M4.5,9.2 H11.5 M4.5,11.4 H9.5", stroke="#6F8AC0", w=1, cap="butt")
    if over:
        over(c)


def zipper(c):
    """Reißverschluss für gepackte Ordner."""
    c.path("M24,18 V41", stroke="#4E5666", w=4.4, cap="butt")
    for i in range(8):
        c.path(f"M{21.6 if i % 2 else 23.4},{19.6 + i * 2.7:g} h3", stroke="#E6EAF2", w=1.4, cap="butt")
    c.rect(21, 34, 6.4, 7.6, c.lin(METAL), "#3A4254", 1, 1.2)
    c.ell(24.2, 38.8, 1.2, fill="#3A4254")


def archive(c):
    folder(c, badge=zipper)


def archive16(c):
    folder16(c)
    c.path("M8,3.5 V13", stroke="#4E5666", w=2.4, cap="butt")
    c.path("M7.2,5 h1.6 M7.2,7 h1.6 M7.2,9 h1.6", stroke="#E6EAF2", w=0.9, cap="butt")
    c.rect(6.6, 10.2, 2.8, 3, "#CFD3DC", "#3A4254", 0.7)


def executable(c):
    c.shadow(24, 41, 20, 3.2)
    c.rect(4.5, 8, 39, 30, c.lin((("0", "#FFFFFF"), ("1", "#DFE6F4"))), INK, 1.2, 1.8)
    c.path("M4.5,15 V9.8 Q4.5,8 6.3,8 H41.7 Q43.5,8 43.5,9.8 V15 Z", c.lin((("0", "#5E9BFA"), ("0.4", "#2A63DA"), ("1", "#1A47B0"))), INK, 1.2)
    for x, col in ((28.6, "#5E9BFA"), (33.2, "#5E9BFA"), (37.8, "#E1492C")):
        c.rect(x, 9.7, 3.6, 3.5, col, WHITE, 0.7, 0.6)
    c.path("M9,20 H20 M9,24 H18 M9,28 H20 M9,32 H16", stroke="#8FA6D0", w=1.6, cap="butt")
    c.rect(23, 18.6, 16.6, 15.4, c.lin(SCREEN, 0.5, 1), "#274C8F", 0.9)


def executable16(c):
    c.rect(1.5, 2.5, 13, 11, "#FFFFFF", INK, 1, 0.8)
    c.rect(1.5, 2.5, 13, 3, "#2A63DA", INK, 1, 0.8)
    c.path("M3.4,8 H7 M3.4,10.4 H7", stroke="#8FA6D0", w=1, cap="butt")
    c.rect(8.4, 7.4, 4.6, 4.4, "#5B95EC", "#274C8F", 0.6)


# --- Meldungen ----------------------------------------------------------------------------------

def dialog_error(c):
    c.shadow(24, 44, 16, 2.8)
    c.ell(24, 23.5, 19, fill=c.rad((("0", "#FFB39C"), ("0.45", "#E2452F"), ("1", "#9C1503")), 0.36, 0.26, 0.8), stroke="#6E0F02", w=1.4)
    c.ell(24, 23.5, 17, stroke=WHITE, w=1.2, op=0.45)
    c.path("M17,16.5 L31,30.5 M31,16.5 L17,30.5", stroke=WHITE, w=5.2)


def dialog_warning(c):
    c.shadow(24, 43, 19, 2.8)
    c.path("M24,4.5 Q25.8,4.5 27,6.4 L44,37.4 Q45.6,41 42,41 H6 Q2.4,41 4,37.4 L21,6.4 Q22.2,4.5 24,4.5 Z",
           c.lin((("0", "#FFF3A6"), ("0.5", "#FFD83B"), ("1", "#EDA70F"))), "#7A5200", 1.6)
    c.path("M24,14.4 V27.6", stroke="#1E1700", w=5)
    c.ell(24, 34.6, 2.8, fill="#1E1700")


def bubble(c, draw):
    """Sprechblase für Hinweis und Frage."""
    c.shadow(24, 44, 14, 2.6)
    c.path("M24,4 Q44,4 44,20.6 Q44,34.6 30,37 L29,44 L21,37.4 Q4,36 4,20.6 Q4,4 24,4 Z",
           c.lin((("0", "#FFFFFF"), ("1", "#D3E1F6"))), "#7C93BC", 1.4)
    draw(c)


def dialog_info(c):
    def draw(c):
        c.ell(24, 11.8, 3, fill="#1F52B8")
        c.path("M20.4,18.4 H25.2 V30 M20,30.2 H29.4", stroke="#1F52B8", w=3.8, cap="butt")
    bubble(c, draw)


def dialog_question(c):
    def draw(c):
        c.path("M17.4,15.6 Q17.4,9.6 24,9.6 T30.4,15 Q30.4,18 27,20 Q24.2,21.6 24.2,24.6", stroke="#1F52B8", w=4.2)
        c.ell(24.2, 30.6, 2.7, fill="#1F52B8")
    bubble(c, draw)


# --- Infobereich (16×16, für alle Größen) --------------------------------------------------------

def volume(c, level):
    c.path("M1.4,5.6 H4.2 L8.4,2 V14 L4.2,10.4 H1.4 Z", c.lin((("0", "#FFFFFF"), ("0.5", "#D8DDE8"), ("1", "#9AA3B6")), 0.3, 1), INK, 1)
    c.path("M4.2,5.8 V10.2", stroke="#7C879E", w=0.8, cap="butt")
    if level == 0:
        c.group("translate(8.6,4.4)", cross, s=7.2, w=1.7)
    for i, d in enumerate(("M10.2,6.2 Q11.4,8 10.2,9.8", "M12,4.4 Q14,8 12,11.6", "M13.6,2.6 Q16.6,8 13.6,13.4")[:level]):
        c.path(d, stroke=INK, w=1.9)
        c.path(d, stroke=WHITE, w=1)


def battery(c, percent, charging):
    c.rect(5.6, 0.8, 4.8, 2, "#CFD3DC", INK, 0.9, 0.5)
    c.rect(3.2, 2.4, 9.6, 13, c.lin((("0", "#FFFFFF"), ("0.4", "#D3D8E3"), ("1", "#8F96A6")), 1, 0), INK, 1, 1.2)
    c.rect(4.8, 4, 6.4, 9.8, "#3B4356")
    h = round(9.8 * percent / 100, 2)
    if h:
        stops = RED if percent <= 10 else AMBER if percent <= 20 else GREEN
        c.rect(4.8, round(13.8 - h, 2), 6.4, h, c.lin((("0", stops[0][1]), ("0.5", stops[1][1]), ("1", stops[2][1])), 1, 0))
    if charging:
        c.path("M9.6,3.4 L4.4,9.6 H7.6 L6.2,14 L11.8,7.6 H8.6 Z", "#FFE45C", "#6B4406", 0.8)


def mini_monitor(c, on=True):
    """Monitor 9×8 für den Infobereich."""
    c.rect(0, 0, 9, 6.6, c.lin(CASE), INK, 0.9, 0.7)
    c.rect(1.3, 1.3, 6.4, 3.9, c.lin((("0", "#CDEBFF"), ("1", "#3F86E6"))) if on else "#4A5364", "#274C8F" if on else "#2A3040", 0.5)
    c.path("M3,6.8 H6 V8 H3 Z", "#D8D5C6", INK, 0.7)


def wired(c, on=True, mark=None):
    c.group("translate(6,1)", mini_monitor, on=on)
    c.group("translate(1,6.4)", mini_monitor, on=on)
    if mark:
        mark(c)


def wifi(c, percent, mark=None):
    """Signalbalken; graue Balken zeigen fehlende Stärke."""
    steps = {0: 0, 20: 1, 40: 2, 60: 3, 80: 4, 100: 5}[percent]
    for i in range(5):
        x, h = 1 + i * 3, 3.2 + i * 2.5
        on = i < steps
        c.rect(x, round(14.5 - h, 2), 2.2, h,
               c.lin((("0", "#A6E88C"), ("1", "#2F9A2A"))) if on else "#C9CFDB", "#14590F" if on else "#6B7386", 0.8)
    if mark:
        mark(c)


def red_x(c):
    c.group("translate(8,8)", cross, s=8, w=1.9)


def warn_mark(c):
    c.group("translate(7.2,7.6) scale(0.62)", badge_warn)


def lock_mark(c):
    c.group("translate(0.4,0) scale(0.62)", badge_lock)


def wifi_plain(c, on):
    """Funkmast als Schalter-Symbol."""
    c.path("M8,7 L5,14.5 M8,7 L11,14.5 M6.2,11.6 H9.8", stroke=INK, w=1.6)
    c.ell(8, 5.4, 1.7, fill=c.rad(((0, "#FFE9A0"), (1, "#E08A12"))), stroke="#7A4C05", w=0.8)
    col = WHITE if on else "#C9CFDB"
    for d in ("M4.8,2.4 Q3.2,5.4 4.8,8.4", "M11.2,2.4 Q12.8,5.4 11.2,8.4", "M2.4,0.9 Q-0.2,5.4 2.4,9.9", "M13.6,0.9 Q16.2,5.4 13.6,9.9"):
        c.path(d, stroke=INK, w=2)
        c.path(d, stroke=col, w=1.1)
    if not on:
        red_x(c)


# --- Liste --------------------------------------------------------------------------------------
# Name: (Kontext, Zeichnung 48, Zeichnung 16 oder None, Aliase) bzw. ("any", Kontext, Zeichnung 16, Aliase)

def fold(inside=None, badge=None, small=None, col=YELLOW_FOLDER):
    return (lambda c: folder(c, col, inside, badge)), (lambda c: folder16(c, col, small))


def catalog():
    icons = {}

    def add(context, name, big, small=None, alias=""):
        assert name not in icons, name
        icons[name] = {"context": context, "48": big, "16": small, "alias": alias.split()}

    def any_size(context, name, draw, alias=""):
        icons[name] = {"context": context, "scalable": draw, "alias": alias.split()}

    # (1) Ordner
    add("places", "folder", folder, folder16, "inode-directory folder-yellow")
    add("places", "folder-open", folder_open, folder_open16)
    for col in ("red", "blue", "green", "cyan", "violet", "magenta", "orange", "brown", "grey", "black"):
        add("places", f"folder-{col}", *fold(col=hue(col)))
    add("places", "folder-documents", *fold(at(14, 5, sheet, turn=4, w=20, h=26, lines=5),
        small=lambda c: c.group("translate(7.2,4.6) scale(0.42)", sheet, lines=4, sw=2)), "folder-text folder-txt")
    add("places", "folder-pictures", *fold(at(13, 4, photo, 1.12, 5),
        small=lambda c: c.group("translate(5.6,6.4) scale(0.42)", photo)), "folder-image folder-images folder-picture")
    add("places", "folder-music", *fold(badge=at(21, 17, note, 1.2),
        small=lambda c: c.group("translate(6.4,5.4) scale(0.5)", note)), "folder-sound library-music")
    add("places", "folder-videos", *fold(at(12, 5, film, 1.18, 5),
        small=lambda c: c.group("translate(5.4,7) scale(0.44)", film)), "folder-video")
    add("places", "folder-download", *fold(badge=at(24, 20, download_badge, 1.1),
        small=lambda c: c.group("translate(6.6,5.8) scale(0.46)", download_badge)), "folder-downloads")
    add("places", "folder-network", (lambda c: folder(c, badge=at(22, 20, globe, 1.05))), net_folder16,
        "folder-remote folder-public folder-publicshare folder-html folder_html")
    add("places", "folder-favorites", *fold(badge=at(23, 20, star_badge, 1.15),
        small=lambda c: c.group("translate(6.6,5.4) scale(0.5)", star_badge)), "folder-bookmark favorites")
    add("places", "folder-locked", *fold(badge=at(27, 20, badge_lock, 1.45),
        small=lambda c: c.group("translate(8.2,5.6) scale(0.62)", badge_lock)), "folder-encrypted")
    add("places", "user-home", home, home16)
    add("places", "user-desktop", desktop, desktop16, "folder-desktop desktop")
    # (2) Laufwerke und Geräte
    add("devices", "computer", computer, computer16)
    add("devices", "drive-harddisk", (lambda c: drive(c, hdd_front)), drive16)
    add("devices", "drive-optical", optical, optical16)
    add("devices", "drive-removable-media", (lambda c: drive(c, usb_front)), usb16)
    any_size("devices", "media-optical", lambda c: c.group("scale(0.3333)", lambda c: (c.shadow(24, 43.5, 15, 2.8), disc(c))))
    add("devices", "media-floppy", floppy)
    add("devices", "media-flash", flash)
    add("devices", "printer", printer, printer16)
    any_size("devices", "network-wired", wired)
    add("places", "network-workgroup", neighbours_globe)
    add("places", "network-server", server)
    # (3) Papierkorb
    add("places", "user-trash", (lambda c: trash_body(c, False)), (lambda c: trash16(c, False)), "folder-trash")
    add("places", "user-trash-full", (lambda c: trash_body(c, True)), (lambda c: trash16(c, True)))
    # (4) Startmenü, Sitzung, Programme
    add("apps", "systemsettings", control_panel)
    add("apps", "system-run", run_window)
    add("apps", "help-browser", help_ball, None, "system-help help-contents")
    add("apps", "system-search", search, (lambda c: c.group("translate(0.4,0.4) scale(0.6)", lens, w=1.1)), "edit-find")
    add("apps", "internet-web-browser", web)
    add("apps", "internet-mail", mail)
    add("apps", "system-file-manager", explorer, None, "org.kde.dolphin")
    add("apps", "utilities-terminal", terminal, None, "org.kde.konsole")
    add("apps", "accessories-text-editor", notepad, None, "kwrite org.kde.kwrite")
    add("apps", "accessories-calculator", calculator, None, "kcalc org.kde.kcalc")
    add("actions", "document-open-recent", recent)
    add("actions", "system-shutdown", shutdown)
    add("actions", "system-reboot", reboot)
    add("actions", "system-suspend", suspend)
    add("actions", "system-suspend-hibernate", lambda c: suspend(c, BLUE, "#1B3C86"), None, "system-hibernate")
    add("actions", "system-suspend-inhibited", lambda c: suspend(c, blocked=True))
    add("actions", "system-log-out", logout)
    add("actions", "system-lock-screen", lock)
    add("actions", "system-switch-user", switch_user)
    # Werkzeugleiste
    add("actions", "go-previous", lambda c: round_arrow(c, 180))
    add("actions", "go-next", lambda c: round_arrow(c, 0))
    add("actions", "go-up", go_up, go_up16)
    add("actions", "go-home", home, home16)
    add("actions", "view-refresh", refresh)
    add("actions", "process-stop", stop)
    add("actions", "folder-new", folder_new, folder_new16, "folder-add")
    add("actions", "edit-cut", cut)
    add("actions", "edit-copy", copy)
    add("actions", "edit-paste", paste)
    add("actions", "edit-delete", delete)
    add("actions", "edit-undo", undo)
    add("actions", "edit-redo", lambda c: undo(c, True))
    add("actions", "document-new", doc_new)
    add("actions", "document-open", folder_open, folder_open16)
    add("actions", "document-save", floppy)
    add("actions", "document-print", printer, printer16)
    add("actions", "document-properties", doc_props)
    # (5) Dateitypen
    archives = ("zip gzip x-gzip x-tar x-compressed-tar x-bzip x-bzip-compressed-tar x-lzma-compressed-tar "
                "x-xz-compressed-tar x-zstd-compressed-tar x-7z-compressed x-rar vnd.rar x-archive x-arj x-lha x-compress "
                "x-java-archive x-deb x-rpm vnd.debian.binary-package")
    add("mimetypes", "text-x-generic", (lambda c: page(c, 8)), (lambda c: page16(c, lines=True)))
    add("mimetypes", "image-x-generic", (lambda c: page(c, 0, at(12, 16, photo, 1.1))),
        lambda c: page16(c, lambda c: c.group("translate(3.6,6.6) scale(0.4)", photo)))
    add("mimetypes", "audio-x-generic", (lambda c: page(c, 0, at(13, 15, note, 1.2))),
        lambda c: page16(c, lambda c: c.group("translate(3.6,5) scale(0.46)", note)))
    add("mimetypes", "video-x-generic", (lambda c: page(c, 0, at(12, 17, film, 1.1))),
        lambda c: page16(c, lambda c: c.group("translate(3.6,6.8) scale(0.4)", film)))
    add("mimetypes", "text-html", (lambda c: page(c, 0, at(12.5, 14.5, globe, 1.05))),
        lambda c: page16(c, lambda c: c.group("translate(3.5,5) scale(0.41)", globe)))
    add("mimetypes", "package-x-generic", archive, archive16, " ".join("application-" + a for a in archives.split()))
    add("mimetypes", "application-x-executable", executable, executable16,
        "application-x-ms-dos-executable application-x-msdownload application-vnd.microsoft.portable-executable")
    add("mimetypes", "unknown", page, page16, "application-octet-stream application-x-zerosize")
    # Meldungen
    add("status", "dialog-error", dialog_error)
    add("status", "dialog-warning", dialog_warning)
    add("status", "dialog-information", dialog_info)
    add("status", "dialog-question", dialog_question)
    # (6) Infobereich
    for name, level in (("muted", 0), ("low", 1), ("medium", 2), ("high", 3)):
        any_size("status", f"audio-volume-{name}", lambda c, v=level: volume(c, v))
    for p in range(0, 101, 10):
        al = {100: "battery-full", 10: "battery-low", 20: "battery-caution"}.get(p, "")
        any_size("status", f"battery-{p:03d}", lambda c, p=p: battery(c, p, False), al)
        any_size("status", f"battery-{p:03d}-charging", lambda c, p=p: battery(c, p, True), al and al + "-charging")
    any_size("status", "network-wired-activated", wired)
    any_size("status", "network-wired-activated-limited", lambda c: wired(c, True, warn_mark), "network-limited")
    any_size("status", "network-wired-activated-locked", lambda c: wired(c, True, lambda c: c.group("translate(8.4,6.8) scale(0.62)", badge_lock)))
    any_size("status", "network-wired-disconnected", lambda c: wired(c, False), "network-wired-unavailable")
    any_size("status", "network-unavailable", lambda c: wired(c, False, red_x), "network-offline")
    near = {0: "network-wireless-connected-00", 20: "network-wireless-connected-20 network-wireless-connected-25",
            40: "network-wireless-connected-40 network-wireless-connected-50", 60: "network-wireless-connected-60",
            80: "network-wireless-connected-75 network-wireless-connected-80", 100: "network-wireless-connected-100"}
    for p in range(0, 101, 20):
        any_size("status", f"network-wireless-{p}", lambda c, p=p: wifi(c, p), near[p])
        any_size("status", f"network-wireless-{p}-locked", lambda c, p=p: wifi(c, p, lock_mark))
        any_size("status", f"network-wireless-{p}-limited", lambda c, p=p: wifi(c, p, warn_mark))
    any_size("status", "network-wireless-disconnected", lambda c: wifi(c, 0, red_x))
    any_size("status", "network-wireless-on", lambda c: wifi_plain(c, True), "network-wireless-available network-wireless-acquiring")
    any_size("status", "network-wireless-off", lambda c: wifi_plain(c, False))
    return icons


CONTEXTS = {"places": "Places", "devices": "Devices", "apps": "Applications", "actions": "Actions",
            "mimetypes": "MimeTypes", "status": "Status"}
SIZES = {"16": (16, 8, 22), "48": (48, 23, 512), "scalable": (48, 8, 512)}
PIXELS = {"16": 16, "48": 48, "scalable": 16}


def index_theme(dirs):
    out = [f"# {NOTE}", "[Icon Theme]", "Name=Luna", "Comment=XP-artige Symbole (plasma-xp-overlay), Rest aus Breeze",
           "Comment[en]=XP-style icons (plasma-xp-overlay), everything else from Breeze", "Inherits=breeze,hicolor",
           "Example=folder", "DisplayDepth=32",
           "# Geerbte Breeze-Symbole sollen weiter die Farben des Farbschemas annehmen", "FollowsColorScheme=true",
           "KDE-Extensions=.svg", "",
           "DesktopDefault=48", "DesktopSizes=16,22,32,48,64,128,256", "ToolbarDefault=22", "ToolbarSizes=16,22,32,48",
           "MainToolbarDefault=22", "MainToolbarSizes=16,22,32,48", "SmallDefault=16", "SmallSizes=16,22,32,48",
           "PanelDefault=48", "PanelSizes=16,22,32,48,64,128,256", "DialogDefault=32", "DialogSizes=16,22,32,48,64,128,256",
           "", "Directories=" + ",".join(dirs)]
    for d in dirs:
        group, context = d.split("/")
        size, low, high = SIZES[group]
        out += ["", f"[{d}]", f"Size={size}", f"MinSize={low}", f"MaxSize={high}", f"Context={CONTEXTS[context]}", "Type=Scalable"]
    return "\n".join(out) + "\n"


def build():
    """Alle Dateien: Pfad -> Text oder ("link", Ziel)."""
    files, owner = {}, {}
    for name, icon in catalog().items():
        for group in SIZES:
            draw = icon.get(group)
            if not draw:
                continue
            # Nur eine Zeichnung vorhanden: für alle Größen
            folder_name = "scalable" if group == "48" and not icon.get("16") else group
            c = Icon(PIXELS[group])
            draw(c)
            base = f"{folder_name}/{icon['context']}"
            files[f"{base}/{name}.svg"] = c.svg()
            for alias in icon["alias"]:
                files[f"{base}/{alias}.svg"] = ("link", f"{name}.svg")
        for n in [name, *icon["alias"]]:
            assert n not in owner, f"{n} doppelt: {owner.get(n)} und {name}"
            owner[n] = name
    dirs = sorted({str(Path(p).parent) for p in files}, key=lambda d: (list(SIZES).index(d.split("/")[0]), d))
    files["index.theme"] = index_theme(dirs)
    return files


def current(path):
    if path.is_symlink():
        return "link", str(path.readlink())
    return path.read_text(encoding="utf-8") if path.is_file() else None


def main(argv):
    if "--list" in argv:
        for name, icon in catalog().items():
            print(f"{icon['context']:10} {name}" + (f"  ({', '.join(icon['alias'])})" if icon["alias"] else ""))
        return 0
    files = build()
    present = {str(p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_symlink() or p.is_file()} if OUT.is_dir() else set()
    stale = sorted(f for f in files if current(OUT / f) != files[f])
    extra = sorted(present - set(files) - {".gitkeep"})
    if "--check" in argv:
        for f in stale + extra:
            print(f"veraltet: {OUT.relative_to(ROOT)}/{f}")
        if stale or extra:
            print("Bitte ausführen: python3 tools/make-icons.py")
            return 1
        print(f"OK: {len(files)} Dateien des Icon-Themes aktuell")
        return 0
    for f in extra:
        # nur eigene Erzeugnisse: SVGs und Aliase dieses Themes
        if f.endswith(".svg"):
            (OUT / f).unlink()
    for f in stale:
        path = OUT / f
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_symlink() or path.exists():
            path.unlink()
        if isinstance(files[f], tuple):
            path.symlink_to(files[f][1])
        else:
            path.write_text(files[f], encoding="utf-8")
    print(f"{len(files)} Dateien ({len(stale)} neu) nach {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
