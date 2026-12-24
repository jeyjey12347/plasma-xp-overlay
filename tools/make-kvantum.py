#!/usr/bin/env python3
"""Erzeugt das Kvantum-Theme „Luna“ (Qt-Bedienelemente im XP-Stil) aus tokens/luna.json.

Aufruf:
  python3 tools/make-kvantum.py           # schreibt src/kvantum/Luna/{Luna.kvconfig,Luna.svg}
  python3 tools/make-kvantum.py --check   # prüft nur, ob die Dateien aktuell sind

Ergebnis liegt im Git (Text). Nicht von Hand bearbeiten.

Format nach Kvantum 1.1.9 (doc/Theme-Config, doc/Theme-Making.pdf, style/themeconfig/):
  Rahmen    NAME-ZUSTAND-top|bottom|left|right|topleft|topright|bottomleft|bottomright
  Fläche    NAME-ZUSTAND
  Zustände  normal, focused (= unter der Maus), pressed, toggled, disabled
  Zeichen   NAME-ZUSTAND bzw. NAME-RICHTUNG-ZUSTAND (Pfeile)
Fehlt eine Sektion oder ein Element, nimmt Kvantum Werte und Grafik aus seinem eingebauten
(dunklen) Standard-Theme. Deshalb legt diese Datei jede Sektion selbst fest und zeichnet
jedes Element, auf das sie verweist (tests/test-kvantum.py prüft das).
Ausrichtung wie von Kvantum verlangt: Bildlaufleiste und Regler senkrecht, Reiter oben,
Fortschritt waagerecht; Kvantum dreht selbst.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from luna_tokens import ROOT, load_variant, mix  # noqa: E402
from svgframe import Fill, Rect, Ring, SvgDoc, _fmt  # noqa: E402

THEME = "Luna"
OUT = ROOT / "src" / "kvantum" / THEME
LICENSE_NOTE = "SPDX-License-Identifier: CC-BY-SA-4.0 – erzeugt von tools/make-kvantum.py, nicht von Hand bearbeiten"
WHITE, BLACK = "#FFFFFF", "#000000"
EDGES = ("topleft", "top", "topright", "left", "right", "bottomleft", "bottom", "bottomright")
ALL = EDGES + ("center",)


class Painter:
    """Kleine Hilfe über SvgDoc für Kvantums Namen."""

    def __init__(self, t):
        self.t = t
        self.doc = SvgDoc()

    def framed(self, name, w, h, borders, radii, layers_fn, frame=True, interior=True):
        """Rahmen NAME-top … und Fläche NAME (ohne -center)."""
        pieces = (EDGES if frame else ()) + (("center",) if interior else ())
        return self.doc.frame(name, w, h, borders, radii, None, pieces=pieces,
                              gradient_factory=layers_fn, center_id=name)

    def element(self, ident, w, h, inner_fn):
        x0, y0 = self.doc.place(w, h)
        self.doc.raw(ident, x0, y0, w, h, inner_fn(x0, y0))

    def empty(self, ident, w=4, h=4):
        """Absichtlich leeres Element (verhindert, dass Kvantum die Standardgrafik nimmt)."""
        self.element(ident, w, h, lambda x, y: "")

    def vgrad(self, stops, y0, h):
        return self.doc.linear_gradient(stops, y1=y0, y2=y0 + h)

    def hgrad(self, stops, x0, w):
        return self.doc.linear_gradient(stops, x1=x0, y1=0, x2=x0 + w, y2=0)

    def dgrad(self, stops, x0, y0, w, h):
        return self.doc.linear_gradient(stops, x1=x0, y1=y0, x2=x0 + w, y2=y0 + h)


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{_fmt(x)}" y="{_fmt(y)}" width="{_fmt(w)}" height="{_fmt(h)}" fill="{fill}"{extra}/>'


def path(d, fill="none", stroke=None, width=None, extra=""):
    s = f' stroke="{stroke}" stroke-width="{_fmt(width)}"' if stroke else ""
    return f'<path d="{d}" fill="{fill}"{s}{extra}/>'


def glow(spec, w, h):
    """Innenleuchten wie CSS „inset box-shadow“: spec = [(dx, dy, farbe), …], erste oben.
    Liegt innerhalb der 1-px-Kontur (Koordinaten relativ zur Form)."""
    out = []
    iw, ih = w - 2, h - 2
    for dx, dy, colr in reversed(spec):
        if dx > 0:
            out.append(Rect(1, 1, dx, ih, colr))
        elif dx < 0:
            out.append(Rect(w - 1 + dx, 1, -dx, ih, colr))
        if dy > 0:
            out.append(Rect(1, 1, iw, dy, colr))
        elif dy < 0:
            out.append(Rect(1, h - 1 + dy, iw, -dy, colr))
    return out


# --- Schaltflächen -----------------------------------------------------------------
def buttons(p):
    t = p.t
    w, h, b = 40, 27, 3
    border = t.color("button.border")
    hover = [(-1, 1, t.color("button.hover.1")), (1, 2, t.color("button.hover.2")),
             (-2, 2, t.color("button.hover.3")), (2, -2, t.color("button.hover.4"))]
    focus = [(-1, 1, t.color("button.focus.1")), (1, 2, t.color("button.focus.2")),
             (-2, 2, t.color("button.focus.3")), (1, -1, t.color("button.focus.4")),
             (2, -2, t.color("button.focus.4"))]

    def body(gradient, extra=()):
        def f(x0, y0):
            return [Fill(border), Fill(p.vgrad(t.gradient(gradient), y0, h), inset=1), *extra]
        return f

    for state, fn in (("normal", body("button.background")),
                      ("focused", body("button.background", glow(hover, w, h))),
                      ("pressed", body("button.pressed")),
                      ("toggled", body("button.pressed"))):
        p.framed(f"button-{state}", w, h, (b, b, b, b), 3, fn)
    # Standard-Schaltfläche (Eingabetaste): blauer Leuchtrand wie XP; nur Rahmen
    p.framed("button-default", w, h, (b, b, b, b), 3, body("button.background", glow(focus, w, h)),
             interior=False)
    # Tastaturfokus: blauer Leuchtrand über dem jeweiligen Zustand
    p.framed("button-focus", w, h, (b, b, b, b), 3, lambda x0, y0: glow(focus, w, h), interior=False)
    p.empty("button-default-indicator")

    # Werkzeugknöpfe in Werkzeugleisten: flach, erst unter der Maus ein heller Knopf (geschätzt)
    def tool(edge, gradient):
        return lambda x0, y0: [Fill(edge), Fill(p.vgrad(t.gradient(gradient), y0, h), inset=1)]
    p.framed("tbtn-normal", w, h, (b, b, b, b), 3, lambda x0, y0: [])
    p.framed("tbtn-focused", w, h, (b, b, b, b), 3, tool(t.color("toolbutton.hover.border"), "button.background"))
    p.framed("tbtn-pressed", w, h, (b, b, b, b), 3, tool(t.color("toolbutton.pressed.border"), "button.pressed"))
    p.framed("tbtn-toggled", w, h, (b, b, b, b), 3, tool(t.color("toolbutton.pressed.border"), "button.pressed"))


# --- Pfeile und kleine Zeichen ------------------------------------------------------
ARROWS = {"down": "M1.5,3 L4.5,6 L7.5,3", "up": "M1.5,6 L4.5,3 L7.5,6",
          "left": "M6,1.5 L3,4.5 L6,7.5", "right": "M3,1.5 L6,4.5 L3,7.5"}
TRIANGLES = {"down": "M1,3 L8,3 L4.5,6.5 Z", "up": "M1,6.5 L8,6.5 L4.5,3 Z",
             "left": "M6,1 L6,8 L2.5,4.5 Z", "right": "M3,1 L3,8 L6.5,4.5 Z"}


def _shift(d, x0, y0):
    out, nums = [], d.replace(",", " ").split()
    i = 0
    while i < len(nums):
        tok = nums[i]
        if tok[0].isalpha():
            cmd, tok = tok[0], tok[1:]
            out.append(cmd)
            if not tok:
                i += 1
                continue
        else:
            cmd = None
        x = float(tok)
        y = float(nums[i + 1])
        out.append(f"{_fmt(x + x0)},{_fmt(y + y0)}")
        i += 2
    return " ".join(out).replace("M ", "M").replace("L ", "L")


def triangles(p, name, states, colors):
    """Gefüllte Dreiecke (Menüs, Kopfzeilen, Knöpfe) 9 × 9."""
    for direction, d in TRIANGLES.items():
        for st in states:
            colr = colors.get(st, colors["normal"])
            p.element(f"{name}-{direction}-{st}", 9, 9,
                      lambda x, y, d=d, colr=colr: path(_shift(d, x, y), fill=colr))


def chevrons(p, name, states, colors, width=1.8):
    """XP-Winkel (Bildlauf- und Auswahlknöpfe) 9 × 9."""
    for direction, d in ARROWS.items():
        for st in states:
            colr = colors.get(st, colors["normal"])
            p.element(f"{name}-{direction}-{st}", 9, 9,
                      lambda x, y, d=d, colr=colr: path(_shift(d, x, y), stroke=colr, width=width,
                                                       extra=' stroke-linecap="square"'))


def blue_button(p, x0, y0, w, h, tl, mid, br, top, left, bottom, right, r=2):
    g = p.dgrad([(0, tl), (0.5, mid), (1, br)], x0, y0, w, h)
    return (f'<rect x="{_fmt(x0)}" y="{_fmt(y0)}" width="{_fmt(w)}" height="{_fmt(h)}" rx="{_fmt(r)}" fill="{bottom}"/>'
            f'<rect x="{_fmt(x0)}" y="{_fmt(y0)}" width="{_fmt(w - 1)}" height="{_fmt(h - 1)}" rx="{_fmt(r)}" fill="{right}"/>'
            f'<rect x="{_fmt(x0)}" y="{_fmt(y0)}" width="{_fmt(w - 1)}" height="{_fmt(h - 1.5)}" rx="{_fmt(r)}" fill="{top}"/>'
            f'<rect x="{_fmt(x0 + 1)}" y="{_fmt(y0 + 1)}" width="{_fmt(w - 2)}" height="{_fmt(h - 2)}" rx="{_fmt(max(0, r - 1))}" fill="{g}"/>')


def arrow_button(p, x, y, state, direction, track=False):
    """Hellblauer XP-Pfeilknopf 17 × 17 (Auswahlliste; mit track=True auf der Bildlaufrinne).
    Auch von tools/make-gtk.py benutzt."""
    t = p.t
    c = blue_states(t)[state]
    chev = t.color("dropdown.chevron")
    colr = mix(chev, "#F4F3EE", 0.6) if state == "disabled" else chev
    out = rect(x, y, 17, 17, p.hgrad(t.gradient("scrollbar.track"), x, 17)) if track else ""
    return (out + blue_button(p, x + 1, y, 16, 17, *c)
            + path(_shift(ARROWS[direction], x + 4.5, y + 4), stroke=colr, width=1.8, extra=' stroke-linecap="square"'))


def scroll_grip(p, x, y):
    """Griffrillen 8 × 8 auf dem Schieber (waagerechte Rillen, senkrechte Leiste)."""
    light, dark = p.t.color("scrollbar.grip.light"), p.t.color("scrollbar.grip.dark")
    return "".join(rect(x + 1, y + i * 2, 6, 1, light) + rect(x + 1, y + i * 2 + 1, 6, 1, dark) for i in range(4))


def tree_box(p, x, y, sign):
    """Plus/Minus-Kästchen 9 × 9 in Baumansichten."""
    g = p.dgrad([(0, WHITE), (1, "#C6C5B8")], x, y, 9, 9)
    out = rect(x, y, 9, 9, p.t.color("tree.box.border")) + rect(x + 1, y + 1, 7, 7, g) + rect(x + 2, y + 4, 5, 1, BLACK)
    if sign == "plus":
        out += rect(x + 4, y + 2, 1, 5, BLACK)
    return out


def blue_states(t):
    """Farben der hellblauen XP-Knöpfe (Bildlauf, Auswahl, Drehfeld) je Zustand."""
    n = {k: t.color(f"scrollbutton.normal.{k}") for k in ("tl", "mid", "br", "bottom", "right")}
    out = {"normal": (n["tl"], n["mid"], n["br"], WHITE, WHITE, n["bottom"], n["right"])}
    hv = {k: t.color(f"dropdown.hover.{k}") for k in ("tl", "br", "edge")}
    out["focused"] = (hv["tl"], mix(hv["tl"], hv["br"], 0.5), hv["br"], WHITE, WHITE, hv["edge"], hv["edge"])
    pr = {k: t.color(f"dropdown.pressed.{k}") for k in ("tl", "br", "edge")}
    out["pressed"] = (pr["tl"], mix(pr["tl"], pr["br"], 0.5), pr["br"], pr["edge"], pr["edge"], pr["edge"], pr["edge"])
    out["toggled"] = out["pressed"]
    gray = tuple(mix(c, "#F4F3EE", 0.75) for c in out["normal"])
    out["disabled"] = gray
    return out


# --- Kontrollkästchen und Optionsfelder --------------------------------------------
DISABLED_MARK = "#C3C1B4"   # Häkchen/Punkt deaktiviert (geschätzt, zum Rand #CAC8BB passend)


def check_mark(x0, y0, colr):
    return path(f"M{_fmt(x0 + 3.2)},{_fmt(y0 + 6.2)} L{_fmt(x0 + 5.4)},{_fmt(y0 + 8.6)} L{_fmt(x0 + 9.8)},{_fmt(y0 + 3.6)}",
                stroke=colr, width=2.2, extra=' stroke-linejoin="miter"')


def checkbox(p, x0, y0, state, checked, menu=False):
    """Kontrollkästchen 13 × 13. state: normal, focused (Maus), pressed, disabled;
    checked: "", "checked", "tristate". Auch von tools/make-gtk.py benutzt."""
    t = p.t
    if menu:   # XP-Menüs zeigen nur das Häkchen, ohne Kästchen
        colr = WHITE if state == "focused" else BLACK
        return check_mark(x0, y0, colr) if checked == "checked" else (
            rect(x0 + 4, y0 + 5.5, 5, 2, colr) if checked == "tristate" else "")
    disabled = state == "disabled"
    border = t.color("check.border.disabled" if disabled else "check.border")
    mark = DISABLED_MARK if disabled else t.color("check.mark")
    bg = WHITE if disabled else p.dgrad(t.gradient("check.pressed" if state == "pressed" else "check.background"),
                                        x0 + 1, y0 + 1, 11, 11)
    out = rect(x0, y0, 13, 13, border) + rect(x0 + 1, y0 + 1, 11, 11, bg)
    if state == "focused":
        out += (rect(x0 + 1, y0 + 1, 11, 11, t.color("check.hover.outer"))
                + rect(x0 + 1, y0 + 1, 9, 9, t.color("check.hover.inner"))
                + rect(x0 + 3, y0 + 3, 7, 7, bg))
    if checked == "checked":
        out += check_mark(x0, y0, mark)
    elif checked == "tristate":
        out += rect(x0 + 3, y0 + 3, 7, 7, mark, ' fill-opacity="0.85"')
    return out


def radio(p, x0, y0, state, checked, menu=False):
    """Optionsfeld 13 × 13, Zustände wie checkbox(); checked: bool."""
    t = p.t
    cx, cy = x0 + 6.5, y0 + 6.5
    if menu:
        colr = WHITE if state == "focused" else BLACK
        return f'<circle cx="{_fmt(cx)}" cy="{_fmt(cy)}" r="2.5" fill="{colr}"/>' if checked else ""
    disabled = state == "disabled"
    border = t.color("check.border.disabled" if disabled else "check.border")
    bg = WHITE if disabled else p.dgrad(t.gradient("check.pressed" if state == "pressed" else "check.background"),
                                        x0 + 1, y0 + 1, 11, 11)
    out = (f'<circle cx="{_fmt(cx)}" cy="{_fmt(cy)}" r="6.5" fill="{border}"/>'
           f'<circle cx="{_fmt(cx)}" cy="{_fmt(cy)}" r="5.5" fill="{bg}"/>')
    if state == "focused":
        ring = p.dgrad([(0, t.color("check.hover.inner")), (1, t.color("check.hover.outer"))], x0 + 1, y0 + 1, 11, 11)
        out += (f'<circle cx="{_fmt(cx)}" cy="{_fmt(cy)}" r="5.5" fill="{ring}"/>'
                f'<circle cx="{_fmt(cx)}" cy="{_fmt(cy)}" r="3.6" fill="{bg}"/>')
    if checked:
        dot = DISABLED_MARK if disabled else p.dgrad(
            [(0, t.color("radio.dot.light")), (1, t.color("radio.dot.dark"))], x0 + 4, y0 + 4, 5, 5)
        out += f'<circle cx="{_fmt(cx)}" cy="{_fmt(cy)}" r="2.6" fill="{dot}"/>'
    return out


def checks(p):
    # Deaktiviert zeichnet Kvantum das normale Element halb durchsichtig (kein eigenes Element)
    for prefix, menu in (("checkbox", False), ("menu-checkbox", True), ("item-checkbox", False)):
        for checked in ("", "checked", "tristate"):
            for state in ("normal", "focused"):   # Kvantum kennt hier kein „pressed“
                ident = "-".join(x for x in (prefix, checked, state) if x)
                p.element(ident, 13, 13, lambda x, y, st=state, c=checked, m=menu: checkbox(p, x, y, st, c, m))
    for prefix, menu in (("radio", False), ("menu-radio", True)):
        for checked in ("", "checked"):
            for state in ("normal", "focused"):
                ident = "-".join(x for x in (prefix, checked, state) if x)
                p.element(ident, 13, 13, lambda x, y, st=state, c=checked, m=menu: radio(p, x, y, st, c, m))


# --- Eingabefelder, Auswahllisten, Drehfelder --------------------------------------
def inputs(p):
    t = p.t
    w, h = 40, 23
    edge = t.color("input.border")
    view = t.color("view.background")
    for name in ("lineedit", "combo"):
        for state in ("normal", "focused", "pressed", "toggled"):
            if name == "lineedit" and state in ("pressed", "toggled"):
                continue
            p.framed(f"{name}-{state}", w, h, (2, 2, 2, 2), 0,
                     lambda x0, y0: [Fill(edge), Fill(view, inset=1)])
    # Pfeilknopf der Auswahlliste als eigenes Zeichen (blauer XP-Knopf mit Winkel)
    chev = t.color("dropdown.chevron")
    for state, c in blue_states(t).items():
        colr = mix(chev, "#F4F3EE", 0.6) if state == "disabled" else chev
        p.element(f"carrow-{state}", 17, 17, lambda x, y, st=state: arrow_button(p, x, y, st, "down"))
    # Drehfeld-Knöpfe: hellblau wie die Auswahl (Fläche + Rahmen)
    for state, c in blue_states(t).items():
        if state == "disabled":
            continue
        tl, mid, br, top, left, bottom, right = c
        p.framed(f"spin-{state}", 20, 20, (2, 2, 2, 2), 2,
                 lambda x0, y0, c=c: [Fill(c[5]), Fill(c[3], inset=0), Rect(1, 1, 18, 18, c[0]),
                                      Fill(p.dgrad([(0, c[0]), (0.5, c[1]), (1, c[2])], x0, y0, 20, 20), inset=1),
                                      Rect(0, -1, None, 1, c[5]), Rect(-1, 0, 1, None, c[6])])
    chevrons(p, "sparrow", ("normal", "focused", "pressed", "toggled", "disabled"),
             {"normal": chev, "disabled": mix(chev, "#F4F3EE", 0.6)}, width=1.6)
    # Drehfelder mit Plus/Minus statt Pfeilen (QAbstractSpinBox::PlusMinus)
    for sign, d in (("plus", "M1.5,4.5 L7.5,4.5 M4.5,1.5 L4.5,7.5"), ("minus", "M1.5,4.5 L7.5,4.5")):
        for st in ("normal", "focused", "pressed", "toggled", "disabled"):
            colr = mix(chev, "#F4F3EE", 0.6) if st == "disabled" else chev
            p.element(f"sparrow-{sign}-{st}", 9, 9,
                      lambda x, y, d=d, colr=colr: path(_shift(d, x, y), stroke=colr, width=1.6))


# --- Bildlaufleiste -----------------------------------------------------------------
def scrollbar(p):
    t = p.t
    track = t.gradient("scrollbar.track")
    p.element("sgroove-normal", 17, 40, lambda x, y: rect(x, y, 17, 40, p.hgrad(track, x, 17)))
    for glowname in ("sgroove-normal-topglow", "sgroove-normal-bottomglow"):
        p.empty(glowname)
    # Pfeilknöpfe: Kvantum zeichnet sie nur als Zeichen über die ganze Knopffläche
    # (CE_ScrollBarAddLine → renderIndicator), also Knopf und Winkel in einem Element.
    # Gezeichnet senkrecht; für waagerechte Leisten spiegelt Kvantum an der Diagonale.
    for state in blue_states(t):
        for direction in ARROWS:
            p.element(f"sarrow-{direction}-{state}", 17, 17,
                      lambda x, y, st=state, d=direction: arrow_button(p, x, y, st, d, track=True))
    # Schieber: weißer Rand, Fläche, rechts 3 px Schatten, oben/links 1 px Kante
    thumb, shade, edge = t.color("scrollbar.thumb"), t.color("scrollbar.thumb.shade"), t.color("scrollbar.thumb.edge")
    states = {"normal": (thumb, shade, edge),
              "focused": (mix(thumb, WHITE, 0.3), mix(shade, WHITE, 0.3), mix(edge, WHITE, 0.2)),
              "pressed": (mix(thumb, "#8CB0F8", 0.35), mix(shade, "#8CB0F8", 0.35), mix(edge, "#8CB0F8", 0.35))}
    w, h = 17, 40
    for state, (f, s, e) in states.items():
        p.framed(f"sslider-{state}", w, h, (3, 5, 3, 3), 2,
                 lambda x0, y0, f=f, s=s, e=e: [Fill(WHITE), Fill(e, inset=1), Rect(2, 2, w - 3, h - 3, f),
                                                Rect(w - 4, 2, 3, h - 3, s)])
    for state in ("normal", "focused", "pressed"):
        p.element(f"sgrip-{state}", 8, 8, lambda x, y: scroll_grip(p, x, y))


# --- Reiter ---------------------------------------------------------------------------
def tabs(p):
    t = p.t
    w, h = 40, 22
    border, inactive_border = t.color("tab.border"), t.color("tab.border.inactive")
    hot_edge, hot_glow, selected = t.color("tab.hot.edge"), t.color("tab.hot.glow"), t.color("tab.selected")
    panel = t.gradient("tab.panel")

    def shape(edge, fill_fn, hot, bottom):
        def f(x0, y0):
            out = [Fill(edge), Fill(fill_fn(x0, y0), inset=1)]
            if hot:
                out += [Ring(0, 1, hot_edge, sides="t"), Rect(1, 1, w - 2, 2, hot_glow)]
            out.append(Rect(0, -1, None, 1, bottom))
            return out
        return f

    normal_fill = lambda x0, y0: p.vgrad(t.gradient("tab.background"), y0, h)  # noqa: E731
    p.framed("tab-normal", w, h, (3, 3, 1, 3), (3, 3, 0, 0), shape(inactive_border, normal_fill, False, border))
    p.framed("tab-focused", w, h, (3, 3, 1, 3), (3, 3, 0, 0), shape(inactive_border, normal_fill, True, border))
    p.framed("tab-toggled", w, h, (3, 3, 1, 3), (3, 3, 0, 0),
             shape(border, lambda x0, y0: selected, True, selected))
    p.framed("tabframe-normal", 40, 40, (1, 1, 1, 1), 0,
             lambda x0, y0: [Fill(border), Fill(p.vgrad(panel, y0, 40), inset=1)])
    for st, colr in (("normal", "#6F6F6F"), ("focused", "#C83C1E"), ("pressed", "#8A2A14"), ("disabled", "#B0B0A8")):
        p.element(f"tab-close-{st}", 12, 12,
                  lambda x, y, colr=colr: path(f"M{_fmt(x + 3)},{_fmt(y + 3)} L{_fmt(x + 9)},{_fmt(y + 9)} "
                                               f"M{_fmt(x + 9)},{_fmt(y + 3)} L{_fmt(x + 3)},{_fmt(y + 9)}",
                                               stroke=colr, width=1.8))
    p.element("tab-tear", 2, 20, lambda x, y: rect(x, y, 1, 20, border))


def slider_handle(p, x, y, state):
    """Regler-Griff 21 × 11, Spitze nach rechts (ab x = 15). Auch von tools/make-gtk.py benutzt."""
    t = p.t
    body, shadow, outline = t.color("slider.handle"), t.color("slider.handle.shade"), t.color("slider.handle.edge")
    green, green_l = t.color("slider.handle.green"), t.color("slider.handle.green.light")
    b, g = {"normal": (body, green), "focused": (mix(body, WHITE, 0.6), green_l),
            "pressed": (mix(body, shadow, 0.5), green), "disabled": (body, "#C3C3C0")}[state]
    poly = (f"M{_fmt(x + 0.5)},{_fmt(y + 0.5)} L{_fmt(x + 15)},{_fmt(y + 0.5)} L{_fmt(x + 20.5)},{_fmt(y + 5.5)} "
            f"L{_fmt(x + 15)},{_fmt(y + 10.5)} L{_fmt(x + 0.5)},{_fmt(y + 10.5)} Z")
    return (path(poly, fill=b, stroke=outline, width=1)
            + rect(x + 1, y + 1, 2, 9, g)
            + path(f"M{_fmt(x + 15.5)},{_fmt(y + 1.5)} L{_fmt(x + 19.5)},{_fmt(y + 5.5)} L{_fmt(x + 15.5)},{_fmt(y + 9.5)}",
                   stroke=g, width=1.4)
            + rect(x + 3, y + 8.5, 12, 1.5, shadow, ' fill-opacity="0.7"'))


# --- Fortschritt, Regler ----------------------------------------------------------------
def progress_slider(p):
    t = p.t
    w, h = 40, 14
    edge = t.color("progress.border")
    p.framed("progress-normal", w, h, (2, 2, 2, 2), 2.5,
             lambda x0, y0: [Fill(edge), Fill(WHITE, inset=1)])
    chunk = t.gradient("progressbar.chunk")
    for state, op in (("normal", 1), ("disabled", 0.45)):
        p.element(f"pchunk-{state}", 10, 10,
                  lambda x, y, op=op: rect(x + 2, y, 8, 10, p.vgrad(chunk, y, 10),
                                           f' fill-opacity="{op}"' if op != 1 else ""))
    # Rinne (senkrecht gezeichnet): Kante oben/links dunkel, unten/rechts weiß
    dark, groove = t.color("slider.groove.dark"), t.color("slider.groove")
    for state in ("normal", "toggled"):
        p.framed(f"slgroove-{state}", 4, 30, (1, 1, 1, 1), 0,
                 lambda x0, y0: [Fill(WHITE), Rect(0, 0, 3, 29, dark), Rect(1, 1, 2, 28, groove)])
    p.element("slgroove-tick-normal", 5, 1, lambda x, y: rect(x, y, 5, 1, t.color("secondary.text")))
    # Griff: senkrecht gezeichnet mit Spitze nach rechts (Kvantum dreht für waagerechte Regler)
    for state in ("normal", "focused", "pressed", "disabled"):
        p.element(f"slhandle-{state}", 21, 11, lambda x, y, st=state: slider_handle(p, x, y, st))


# --- Menüs, Listen, Kopfzeilen ------------------------------------------------------------
def menus_views(p):
    t = p.t
    sel = t.color("selection.background")
    p.framed("menu-normal", 30, 30, (1, 1, 1, 1), 0,
             lambda x0, y0: [Fill(t.color("menu.border")), Fill(t.color("menu.background"), inset=1)])
    # „normal“ absichtlich leer (sonst sucht Kvantum im Standard-Theme)
    p.framed("mitem-normal", 30, 20, (0, 0, 0, 0), 0, lambda x0, y0: [], frame=False)
    p.framed("mbitem-normal", 30, 20, (0, 0, 0, 0), 0, lambda x0, y0: [], frame=False)
    for st in ("focused", "pressed", "toggled"):
        p.framed(f"mitem-{st}", 30, 20, (0, 0, 0, 0), 0, lambda x0, y0: [Fill(sel)], frame=False)
        p.framed(f"mbitem-{st}", 30, 20, (0, 0, 0, 0), 0, lambda x0, y0: [Fill(sel)], frame=False)
    p.element("mitem-separator", 30, 9, lambda x, y: rect(x, y + 4, 30, 1, t.color("menu.border")))
    p.element("mitem-tearoff-normal", 20, 8, lambda x, y: rect(x, y + 4, 10, 1, t.color("menu.border")))
    p.element("mitem-tearoff-focused", 20, 8, lambda x, y: rect(x, y + 4, 10, 1, sel))
    for direction in ("left", "right"):
        for st, colr in (("normal", BLACK), ("focused", WHITE), ("disabled", t.color("disabled.text"))):
            p.element(f"mitem-{direction}-{st}", 9, 9,
                      lambda x, y, d=TRIANGLES[direction], colr=colr: path(_shift(d, x, y), fill=colr))
    # Listen: Auswahl in Markierungsblau, kein Hover (wie XP)
    for st in ("pressed", "toggled"):
        p.framed(f"iview-{st}", 30, 20, (0, 0, 0, 0), 0, lambda x0, y0: [Fill(sel)], frame=False)
    p.framed("iview-focused", 30, 20, (0, 0, 0, 0), 0, lambda x0, y0: [], frame=False)
    p.framed("iview-normal", 30, 20, (0, 0, 0, 0), 0, lambda x0, y0: [], frame=False)
    # Spaltenköpfe: hell nach unten, unten 3 Zeilen Schatten; Hover orange (geschätzt)
    w, h = 40, 20
    shades = [t.color("header.shade.1"), t.color("header.shade.2"), t.color("header.shade.3")]
    hot = [t.color("button.hover.2"), t.color("button.hover.3"), t.color("button.hover.4")]
    for st, bottom, top_color in (("normal", shades, WHITE), ("focused", hot, WHITE),
                                  ("pressed", shades, t.color("header.background.bottom"))):
        p.framed(f"header-{st}", w, h, (0, 1, 3, 0), 0,
                 lambda x0, y0, bottom=bottom, top_color=top_color: [
                     Fill(p.vgrad([(0, top_color), (1, t.color("header.background.bottom"))], y0, h)),
                     Rect(0, -3, None, 1, bottom[0]), Rect(0, -2, None, 1, bottom[1]), Rect(0, -1, None, 1, bottom[2])])
    p.element("header-separator", 2, 20,
              lambda x, y: rect(x, y + 3, 1, 14, t.color("header.separator")) + rect(x + 1, y + 3, 1, 14, WHITE))
    triangles(p, "harrow", ("normal", "focused", "pressed", "disabled"),
              {"normal": t.color("menu.border"), "disabled": mix(t.color("menu.border"), WHITE, 0.5)})
    # Baum: Plus/Minus-Kästchen 9 × 9
    for sign in ("plus", "minus"):
        for st in ("normal", "focused", "pressed", "disabled"):
            p.element(f"tree-{sign}-{st}", 9, 9, lambda x, y, sign=sign: tree_box(p, x, y, sign))
    # Gruppen, Tooltips, Fokus
    p.framed("gbox-normal", 30, 30, (4, 4, 4, 4), 4,
             lambda x0, y0: [Ring(0, 1, t.color("groupbox.border"))], interior=False)
    p.framed("tip-normal", 30, 20, (1, 1, 1, 1), 0,
             lambda x0, y0: [Fill(t.color("tooltip.border")), Fill(t.color("tooltip.background"), inset=1)])
    # gepunktete Fokuslinie 1 px wie XP (Kvantum kachelt die Rahmenteile)
    x0, y0 = p.doc.place(2, 2)
    for pos in ("top", "bottom", "left", "right", "topleft", "topright", "bottomleft", "bottomright"):
        horizontal = pos in ("top", "bottom")
        w_, h_ = (2, 1) if horizontal else (1, 2) if pos in ("left", "right") else (1, 1)
        p.element(f"focus-{pos}", w_, h_, lambda x, y: rect(x, y, 1, 1, BLACK))
    _ = (x0, y0)


# --- Werkzeugleisten, Teiler, Größengriff, Andockfenster, Drehregler ---------------------------
def misc(p):
    t = p.t
    dot_d, dot_l = "#C1BEB3", WHITE
    p.element("tbar-handle", 8, 24,
              lambda x, y: "".join(rect(x + 3, y + 2 + i * 4, 2, 2, dot_l) + rect(x + 2, y + 1 + i * 4, 2, 2, dot_d)
                                   for i in range(6)))
    p.element("tbar-separator", 4, 24,
              lambda x, y: rect(x + 1, y + 2, 1, 20, t.color("menu.border")) + rect(x + 2, y + 2, 1, 20, WHITE))
    for st in ("normal", "focused", "pressed"):
        p.element(f"splitgrip-{st}", 16, 6,
                  lambda x, y: "".join(rect(x + 2 + i * 4, y + 2, 2, 2, dot_d) for i in range(4)))
        if st != "pressed":
            p.element(f"sizegrip-{st}", 12, 12,
                      lambda x, y: "".join(rect(x + 9 - 3 * i, y + 9 - 3 * j, 2, 2, dot_d)
                                           for i in range(4) for j in range(4) if i + j <= 3))
    glyph = t.color("dropdown.chevron")
    marks = {
        "close": "M3,3 L9,9 M9,3 L3,9",
        "maximize": "M2.5,2.5 L9.5,2.5 L9.5,9.5 L2.5,9.5 Z M2.5,3.5 L9.5,3.5",
        "restore": "M4.5,2.5 L9.5,2.5 L9.5,7.5 M2.5,4.5 L7.5,4.5 L7.5,9.5 L2.5,9.5 Z",
        "minimize": "M3,9 L9,9",
        "shade": "M3,4 L9,4 M3,6 L9,6",
    }
    for name, d in marks.items():
        for st, colr in (("normal", glyph), ("focused", BLACK), ("pressed", BLACK), ("disabled", "#B0B0A8")):
            p.element(f"mdi-{name}-{st}", 12, 12,
                      lambda x, y, d=d, colr=colr: path(_shift(d, x, y), stroke=colr, width=1.5))
    p.empty("mdi-menu-normal")
    p.element("dial", 40, 40, lambda x, y: f'<circle cx="{x + 20}" cy="{y + 20}" r="19.5" fill="{t.color("input.border")}"/>'
              f'<circle cx="{x + 20}" cy="{y + 20}" r="18.5" fill="{p.dgrad(t.gradient("button.background"), x, y, 0, 40)}"/>')
    p.empty("dial-notches", 40, 40)
    p.element("dial-handle", 6, 6, lambda x, y: f'<circle cx="{x + 3}" cy="{y + 3}" r="3" fill="{t.color("selection.background")}"/>')
    # Pfeile für Knöpfe mit Menü, Werkzeugleisten-Erweiterung, Menü-Bildlauf
    triangles(p, "arrow", ("normal", "focused", "pressed", "toggled", "disabled"),
              {"normal": BLACK, "disabled": t.color("disabled.text")})
    triangles(p, "flat-arrow", ("normal", "focused", "pressed", "toggled", "disabled"),
              {"normal": BLACK, "disabled": t.color("disabled.text")})


def svg(t):
    p = Painter(t)
    for part in (buttons, checks, inputs, scrollbar, tabs, progress_slider, menus_views, misc):
        part(p)
    return p.doc.render(LICENSE_NOTE), p.doc.ids


def kvconfig(t):
    c = t.color
    black, white = BLACK, WHITE
    sel = c("selection.background")
    return f"""# {LICENSE_NOTE}
# Schlüssel nach Kvantum 1.1.9 doc/Theme-Config. Jede Sektion ist ausgeschrieben, damit nichts
# aus dem eingebauten (dunklen) Standard-Theme durchschlägt.
[%General]
author=plasma-xp-overlay
comment=Bedienelemente im Stil von Luna (Blau), eigene Zeichnungen
x11drag=menubar_and_primary_toolbar
alt_mnemonic=true
left_tabs=true
attach_active_tab=true
joined_inactive_tabs=false
mirror_doc_tabs=true
group_toolbar_buttons=false
toolbar_item_spacing=1
toolbar_interior_spacing=2
spread_progressbar=false
progressbar_thickness=14
composite=false
menu_shadow_depth=0
tooltip_shadow_depth=0
translucent_windows=false
blurring=false
popup_blurring=false
animate_states=false
scroll_width=17
scroll_min_extent=17
scroll_arrows=true
scrollbar_in_view=false
transient_scrollbar=false
tree_branch_line=true
groupbox_top_label=false
slider_width=4
slider_handle_width=21
slider_handle_length=11
check_size=13
menu_separator_height=9
submenu_overlap=0
layout_spacing=4
layout_margin=6
splitter_width=6
spin_button_width=16
vertical_spin_indicators=false
inline_spin_indicators=false
combo_as_lineedit=false
combo_menu=false
square_combo_button=true
combo_focus_rect=true
respect_DE=true
no_inactiveness=true
no_window_pattern=true
dialog_button_layout=4
remove_extra_frames=false
fill_rubberband=false
tooltip_delay=-1
submenu_delay=250

[GeneralColors]
window.color={c("window.background")}
base.color={c("view.background")}
alt.base.color={c("view.background.alternate")}
button.color={c("window.background")}
light.color={white}
mid.light.color=#F1EFE2
dark.color={c("menu.border")}
mid.color=#C5C2B2
shadow.color={c("secondary.text")}
highlight.color={sel}
inactive.highlight.color={sel}
tooltip.base.color={c("tooltip.background")}
text.color={c("window.text")}
window.text.color={c("window.text")}
button.text.color={c("window.text")}
disabled.text.color={c("disabled.text")}
tooltip.text.color={c("tooltip.text")}
highlight.text.color={c("selection.text")}
link.color={c("link.text")}
link.visited.color={c("link.visited")}
progress.indicator.text.color={black}
progress.inactive.indicator.text.color={black}

[Hacks]
transparent_dolphin_view=false
transparent_ktitle_label=true
transparent_menutitle=true
respect_darkness=false
force_size_grip=false
normal_default_pushbutton=true
iconless_pushbutton=false
transparent_arrow_button=true
iconless_menu=false
single_top_toolbar=false
style_vertical_toolbars=false
middle_click_scroll=false
kinetic_scrolling=false
no_selection_tint=true
tint_on_mouseover=0
disabled_icon_opacity=50

[PanelButtonCommand]
frame=true
frame.element=button
frame.top=3
frame.bottom=3
frame.left=3
frame.right=3
interior=true
interior.element=button
focusFrame=true
indicator.element=arrow
indicator.size=9
text.margin=true
text.margin.top=3
text.margin.bottom=3
text.margin.left=6
text.margin.right=6
text.iconspacing=4
text.normal.color={black}
text.focus.color={black}
text.press.color={black}
text.toggle.color={black}
text.shadow=false
text.bold=false
min_height=23

[PanelButtonTool]
inherits=PanelButtonCommand
focusFrame=false
text.margin.left=4
text.margin.right=4
min_height=0

[ToolbarButton]
frame.element=tbtn
interior.element=tbtn
indicator.element=arrow
text.normal.color={black}
text.focus.color={black}
text.press.color={black}
text.toggle.color={black}

[ToolbarComboBox]
inherits=ComboBox

[ToolbarLineEdit]
inherits=LineEdit

[Dock]
inherits=PanelButtonCommand
frame=false
interior=false
text.normal.color={black}

[DockTitle]
inherits=PanelButtonCommand
frame=false
interior=false
focusFrame=false
text.margin.top=2
text.margin.bottom=2
text.margin.left=4
text.margin.right=4
text.normal.color={black}
text.focus.color={black}
text.bold=true

[IndicatorSpinBox]
inherits=PanelButtonCommand
frame=true
frame.element=spin
frame.top=2
frame.bottom=2
frame.left=2
frame.right=2
interior=true
interior.element=spin
indicator.element=sparrow
indicator.size=9
focusFrame=false
min_height=0

[RadioButton]
inherits=PanelButtonCommand
frame=false
interior.element=radio
focusFrame=false
text.margin.top=2
text.margin.bottom=2
text.margin.left=3
text.margin.right=3
min_height=0

[CheckBox]
inherits=PanelButtonCommand
frame=false
interior.element=checkbox
focusFrame=false
text.margin.top=2
text.margin.bottom=2
text.margin.left=3
text.margin.right=3
min_height=0

[Focus]
frame=true
frame.element=focus
frame.top=1
frame.bottom=1
frame.left=1
frame.right=1
frame.patternsize=2
interior=false

[GenericFrame]
frame=true
frame.element=lineedit
frame.top=1
frame.bottom=1
frame.left=1
frame.right=1
interior=false

[LineEdit]
frame=true
frame.element=lineedit
frame.top=2
frame.bottom=2
frame.left=2
frame.right=2
interior=true
interior.element=lineedit
text.margin.top=2
text.margin.bottom=2
text.margin.left=2
text.margin.right=2
text.normal.color={black}
min_height=21

[DropDownButton]
inherits=PanelButtonCommand
indicator.element=arrow
focusFrame=false
min_height=0

[IndicatorArrow]
frame=false
interior=false
indicator.element=arrow
indicator.size=9

[ToolboxTab]
inherits=PanelButtonCommand
text.normal.color={black}
text.press.color={black}
text.focus.color={black}

[Tab]
inherits=PanelButtonCommand
frame=true
frame.element=tab
frame.top=3
frame.bottom=1
frame.left=3
frame.right=3
interior=true
interior.element=tab
indicator.element=tab
indicator.size=12
focusFrame=false
text.margin.top=3
text.margin.bottom=3
text.margin.left=8
text.margin.right=8
text.normal.color={black}
text.focus.color={black}
text.press.color={black}
text.toggle.color={black}
min_height=21

[TabFrame]
frame=true
frame.element=tabframe
frame.top=1
frame.bottom=1
frame.left=1
frame.right=1
interior=true
interior.element=tabframe

[TabBarFrame]
frame=false
interior=false

[TreeExpander]
frame=false
interior=false
indicator.element=tree
indicator.size=9

[HeaderSection]
inherits=PanelButtonCommand
frame=true
frame.element=header
frame.top=0
frame.bottom=3
frame.left=0
frame.right=1
interior=true
interior.element=header
indicator.element=harrow
indicator.size=9
focusFrame=false
text.margin.top=2
text.margin.bottom=2
text.margin.left=6
text.margin.right=6
text.normal.color={black}
text.focus.color={black}
text.press.color={black}
text.toggle.color={black}
min_height=0

[SizeGrip]
frame=false
interior=false
indicator.element=sizegrip
indicator.size=12

[Toolbar]
frame=false
interior=false
indicator.element=tbar
indicator.size=16
text.normal.color={black}
text.focus.color={black}
text.press.color={black}
text.toggle.color={black}

[Slider]
frame=true
frame.element=slgroove
frame.top=1
frame.bottom=1
frame.left=1
frame.right=1
interior=true
interior.element=slgroove
focusFrame=false

[SliderCursor]
frame=false
interior=true
interior.element=slhandle
focusFrame=false

[Progressbar]
frame=true
frame.element=progress
frame.top=2
frame.bottom=2
frame.left=2
frame.right=2
interior=true
interior.element=progress
text.normal.color={black}
text.focus.color={black}
text.press.color={black}
text.toggle.color={black}
text.bold=false

[ProgressbarContents]
frame=false
interior=true
interior.element=pchunk
interior.x.patternsize=10
interior.y.patternsize=0
text.normal.color={black}
text.focus.color={black}
text.press.color={black}
text.toggle.color={black}

[ItemView]
frame=false
interior=true
interior.element=iview
text.margin=true
text.margin.top=1
text.margin.bottom=1
text.margin.left=2
text.margin.right=2
text.normal.color={black}
text.focus.color={black}
text.press.color={c("selection.text")}
text.toggle.color={c("selection.text")}
min_height=0

[Splitter]
frame=false
interior=false
indicator.element=splitgrip
indicator.size=16

[Scrollbar]
frame=false
interior=false
indicator.element=sarrow
indicator.size=17

[ScrollbarGroove]
frame=false
interior=true
interior.element=sgroove

[ScrollbarSlider]
frame=true
frame.element=sslider
frame.top=3
frame.bottom=3
frame.left=3
frame.right=5
interior=true
interior.element=sslider
indicator.element=sgrip
indicator.size=8

[MenuItem]
frame=false
interior=true
interior.element=mitem
indicator.element=mitem
indicator.size=9
text.margin=true
text.margin.top=2
text.margin.bottom=2
text.margin.left=4
text.margin.right=4
text.normal.color={black}
text.focus.color={c("selection.text")}
text.press.color={c("selection.text")}
text.toggle.color={c("selection.text")}
min_height=20

[MenuBar]
frame=false
interior=false
text.normal.color={black}

[MenuBarItem]
frame=false
interior=true
interior.element=mbitem
text.margin=true
text.margin.top=2
text.margin.bottom=2
text.margin.left=6
text.margin.right=6
text.normal.color={black}
text.focus.color={c("selection.text")}
text.press.color={c("selection.text")}
text.toggle.color={c("selection.text")}
min_height=0

[TitleBar]
frame=false
interior=false
indicator.element=mdi
indicator.size=12
text.normal.color={black}
text.focus.color={black}
text.bold=true

[ComboBox]
frame=true
frame.element=combo
frame.top=2
frame.bottom=2
frame.left=2
frame.right=2
interior=true
interior.element=combo
indicator.element=carrow
indicator.size=17
focusFrame=false
text.margin.top=2
text.margin.bottom=2
text.margin.left=3
text.margin.right=3
text.normal.color={black}
text.focus.color={black}
text.press.color={black}
text.toggle.color={black}
min_height=21

[Menu]
frame=true
frame.element=menu
frame.top=1
frame.bottom=1
frame.left=1
frame.right=1
interior=true
interior.element=menu
text.normal.color={black}

[GroupBox]
frame=true
frame.element=gbox
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4
interior=false
focusFrame=false
text.normal.color={c("groupbox.title")}
text.focus.color={c("groupbox.title")}
text.press.color={c("groupbox.title")}
text.toggle.color={c("groupbox.title")}
text.bold=false

[ToolTip]
frame=true
frame.element=tip
frame.top=1
frame.bottom=1
frame.left=1
frame.right=1
interior=true
interior.element=tip
text.margin.top=2
text.margin.bottom=2
text.margin.left=3
text.margin.right=3
text.normal.color={c("tooltip.text")}

[Window]
interior=false
frame=false

[Dialog]
interior=false
frame=false
"""


def build():
    t = load_variant("blue")
    image, _ids = svg(t)
    return {f"{THEME}.kvconfig": kvconfig(t), f"{THEME}.svg": image}


def main(argv):
    check = "--check" in argv
    files = build()
    stale = []
    expected = {OUT / rel for rel in files}
    if OUT.exists():
        for f in OUT.rglob("*"):
            if f.is_file() and f not in expected:
                stale.append(str(f.relative_to(ROOT)) + " (überzählig)")
                if not check:
                    f.unlink()
    for rel, content in files.items():
        f = OUT / rel
        if f.exists() and f.read_text(encoding="utf-8") == content:
            continue
        stale.append(str(f.relative_to(ROOT)))
        if not check:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(content, encoding="utf-8")
    if check:
        if stale:
            print("Veraltet – bitte tools/make-kvantum.py ausführen:")
            for s in stale:
                print("  " + s)
            return 1
        print("OK: Kvantum-Theme ist aktuell.")
        return 0
    print(f"Geschrieben: {len(stale)} Datei(en).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
