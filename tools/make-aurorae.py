#!/usr/bin/env python3
"""Erzeugt die Fensterdekoration „Luna Blau“ (Aurorae-SVG-Theme) aus tokens/luna.json.

Aufruf:
  python3 tools/make-aurorae.py           # schreibt src/aurorae/LunaBlue/
  python3 tools/make-aurorae.py --check   # prüft nur, ob die Dateien aktuell sind

Ergebnis liegt im Git (Text-SVGs). Nicht von Hand bearbeiten.

Format nach dem Quelltext von Aurorae v6.8.4 (v2/decorationtheme.cpp, decoration.cpp,
decorationbutton.cpp; siehe docs/DECISIONS.md „Phase 3“):
  metadata.desktop        Pflicht, sonst überspringt Aurorae den Ordner
  LunaBluerc              [General] Textfarben/Ausrichtung, [Layout] Maße in logischen Pixeln
  decoration.svg          KSvg-Rahmen mit den Präfixen decoration, decoration-inactive,
                          decoration-maximized, decoration-maximized-inactive
  minimize/maximize/restore/close.svg
                          je Zustand ein Element <zustand>-center (active, hover, pressed,
                          inactive, hover-inactive, pressed-inactive, deactivated, deactivated-inactive)
Ohne menu.svg zeichnet Aurorae links das Programmsymbol – wie XP.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from luna_tokens import ROOT, load_variant, mix  # noqa: E402
from svgframe import Rect, Ring, SvgDoc, _fmt  # noqa: E402

THEME = "LunaBlue"
OUT = ROOT / "src" / "aurorae" / THEME
LICENSE_NOTE = "SPDX-License-Identifier: CC-BY-SA-4.0 – erzeugt von tools/make-aurorae.py, nicht von Hand bearbeiten"
WHITE = "#FFFFFF"

# Maße nach XP.css (themes/XP/_window.scss): Titelleiste 1 px Kante + 3 px + 21 px + 3 px = 28,
# Rahmen 3 px, Ecken oben 8 (links) und 7 (rechts), Knöpfe 21 px mit 2 px Abstand,
# rechts 5 px Innenabstand + 1 px Kante. Die SVG-Ränder links/rechts sind 8 px breit, damit die
# Eckrundung ganz im Eckstück liegt (KSvg streckt das obere Randstück); was innen über die 3 px
# hinausgeht, ist durchsichtig und liegt unter dem Fensterinhalt.
TITLE_H = 28
FRAME = 3
# KWin hebt Ränder bei „Rahmengröße: Normal“ auf mind. 4 px an (v2/decorationtheme.cpp borders()).
# install.sh --apply stellt „Klein“ ein (3 px wie XP); damit es auch bei 4 px ohne Lücke
# aussieht, ist der untere SVG-Teil 4 px hoch und die 4. Lage wiederholt die innerste Farbe.
SVG_BOTTOM = 4
SVG_SIDE = 8
RADII = (8, 7, 0, 0)
BUTTON = 21
# Maximiert: Titel 2 + 21 + 2 = 25 logische Pixel. KSvg kachelt die Mitte in Gerätepixeln
# (framesvg.cpp paintCenter, tileCenter), deshalb ist die Kachel für Skalierung 1,2 ausgelegt
# (25 × 1,2 = 30). Die Kachel ist doppelt so hoch und unten mit der Endfarbe gefüllt (der Verlauf
# „pad“ setzt sie fort): bei Skalierung > 1,2 wiederholt sich so nie der helle Anfang als Streifen.
MAX_TILE_H = 30
MAX_TILE_TOTAL = 60
INACTIVE_AMOUNT = 0.73   # wie stark inaktive Fenster zur Grundfarbe window.inactive.base gemischt werden
INACTIVE_BUTTON_AMOUNT = 0.55


def palette(t, inactive):
    base = t.color("window.inactive.base")

    def c(v, amount=INACTIVE_AMOUNT):
        return mix(v, base, amount) if inactive else v

    return {
        "l1": c(t.color("window.border")), "l2": c(t.color("window.frame.light.2")),
        "l3": c(t.color("window.frame.light.3")),
        "d1": c(t.color("window.frame.dark.1")), "d2": c(t.color("window.border.dark")),
        "d3": c(t.color("window.frame.dark.3")),
        "title": [(o, c(col)) for o, col in t.gradient("titlebar.active")],
    }


def decoration(t):
    doc = SvgDoc()
    w, h = 2 * SVG_SIDE + 24, TITLE_H + SVG_BOTTOM + 24
    for prefix, inactive in (("decoration", False), ("decoration-inactive", True)):
        pal = palette(t, inactive)

        def layers(x0, y0, pal=pal):
            out = []
            # Rahmen wie die box-shadow-Lagen von XP.css (oberste zuerst genannt, also
            # rückwärts malen). Die 4. Lage füllt nur aus, falls KWin „Rahmengröße: Normal“
            # (mind. 4 px) erzwingt; bei „Klein“ liegt sie unter dem Fensterinhalt.
            shadows = [(-1, pal["d1"]), (1, pal["l1"]), (-2, pal["d2"]), (2, pal["l2"]),
                       (-3, pal["d3"]), (3, pal["l3"]), (-4, pal["d3"]), (4, pal["l3"])]
            for n, colr in reversed(shadows):
                k = abs(n)
                if n > 0:
                    out += [Rect(0, 0, k, None, colr), Rect(0, 0, None, k, colr)]
                else:
                    out += [Rect(-k, 0, k, None, colr), Rect(0, -k, None, k, colr)]
            title = doc.linear_gradient(pal["title"], y1=y0, y2=y0 + TITLE_H)
            out += [
                Rect(0, 0, None, TITLE_H, title),
                Ring(0, 1, pal["l1"], sides="tlr"),          # Kante oben/links samt Rundungen
                Rect(-1, 0, 1, TITLE_H, pal["d2"]),          # rechte Kante der Titelleiste
                Rect(-1, TITLE_H, 1, None, pal["d1"]),       # darunter wieder der Rahmen
                Rect(0, -1, None, 1, pal["d1"]),             # unterste Zeile samt Ecke links dunkel
            ]
            return out

        x0, y0 = doc.frame(prefix, w, h, (TITLE_H, SVG_SIDE, SVG_BOTTOM, SVG_SIDE), RADII, None,
                           pieces=("topleft", "top", "topright", "left", "right",
                                   "bottomleft", "bottom", "bottomright"),
                           gradient_factory=layers)
        # Mitte durchsichtig (Fensterinhalt), muss aber da sein: KSvg erkennt das Präfix daran
        doc.raw(f"{prefix}-center", x0 + SVG_SIDE, y0 + TITLE_H, w - 2 * SVG_SIDE, h - TITLE_H - SVG_BOTTOM, "")
    # Maximiert zeichnet Aurorae nur die Mitte über das ganze Fenster: Verlauf als Kachel
    for prefix, inactive in (("decoration-maximized", False), ("decoration-maximized-inactive", True)):
        pal = palette(t, inactive)
        x0, y0 = doc.place(8, MAX_TILE_TOTAL)
        g = doc.linear_gradient(pal["title"], y1=y0, y2=y0 + MAX_TILE_H)
        doc.raw(f"{prefix}-center", x0, y0, 8, MAX_TILE_TOTAL,
                f'<rect x="{_fmt(x0)}" y="{_fmt(y0)}" width="8" height="{MAX_TILE_TOTAL}" fill="{g}"/>')
        doc.flag(f"{prefix}-hint-tile-center")
    return doc.render(LICENSE_NOTE)


# --- Knöpfe ------------------------------------------------------------------------
STATES = (("active", "normal", False, False), ("hover", "hover", False, False),
          ("pressed", "pressed", False, False), ("inactive", "normal", True, False),
          ("hover-inactive", "hover", True, False), ("pressed-inactive", "pressed", True, False),
          ("deactivated", "normal", False, True), ("deactivated-inactive", "normal", True, True))


def _rrect(x, y, w, h, r, paint, extra=""):
    return (f'<rect x="{_fmt(x)}" y="{_fmt(y)}" width="{_fmt(w)}" height="{_fmt(h)}" '
            f'rx="{_fmt(r)}" fill="{paint}"{extra}/>')


def _evenodd(outer, inner):
    def sq(x, y, w, h):
        return f"M{_fmt(x)},{_fmt(y)} h{_fmt(w)} v{_fmt(h)} h{_fmt(-w)} Z"
    return sq(*outer) + " " + sq(*inner)


def _glyph(kind, x0, y0, body, op):
    a = f' fill-opacity="{op}"' if op != 1 else ""
    sa = f' stroke-opacity="{op}"' if op != 1 else ""
    o = lambda x, y, w, h: (x0 + x, y0 + y, w, h)  # noqa: E731
    if kind == "minimize":
        return f'<rect x="{_fmt(x0 + 5)}" y="{_fmt(y0 + 13)}" width="7" height="3" fill="{WHITE}"{a}/>'
    if kind == "maximize":
        return f'<path fill-rule="evenodd" d="{_evenodd(o(5, 5, 11, 11), o(6, 8, 9, 7))}" fill="{WHITE}"{a}/>'
    if kind == "restore":
        return (f'<path fill-rule="evenodd" d="{_evenodd(o(8, 3, 9, 9), o(9, 5, 7, 6))}" fill="{WHITE}"{a}/>'
                f'<rect x="{_fmt(x0 + 4)}" y="{_fmt(y0 + 8)}" width="9" height="9" fill="{body}"/>'
                f'<path fill-rule="evenodd" d="{_evenodd(o(4, 8, 9, 9), o(5, 10, 7, 6))}" fill="{WHITE}"{a}/>')
    if kind == "close":
        return (f'<path d="M{_fmt(x0 + 5.5)},{_fmt(y0 + 5.5)} L{_fmt(x0 + 15.5)},{_fmt(y0 + 15.5)} '
                f'M{_fmt(x0 + 15.5)},{_fmt(y0 + 5.5)} L{_fmt(x0 + 5.5)},{_fmt(y0 + 15.5)}" '
                f'stroke="{WHITE}" stroke-width="2.4" fill="none"{sa}/>')
    raise ValueError(kind)


def button(t, kind):
    family = "closebutton" if kind == "close" else "titlebutton"
    base = t.color("window.inactive.base")
    doc = SvgDoc()
    for prefix, state, inactive, disabled in STATES:
        def c(name):
            v = t.color(f"{family}.{state}.{name}")
            return mix(v, base, INACTIVE_BUTTON_AMOUNT) if inactive else v
        x0, y0 = doc.place(BUTTON, BUTTON)
        ring = doc.linear_gradient([(0, c("ring.light")), (1, c("ring.dark"))],
                                   x1=x0 + 1, y1=y0 + 1, x2=x0 + 20, y2=y0 + 20)
        body = doc.linear_gradient([(0, mix(c("tl"), WHITE, 0.15)), (0.18, c("tl")), (0.5, c("mid")), (1, c("br"))],
                                   x1=x0 + 2, y1=y0 + 2, x2=x0 + 19, y2=y0 + 19)
        border_op = ' fill-opacity="0.75"' if inactive else ""
        inner = (_rrect(x0, y0, BUTTON, BUTTON, 3, WHITE, border_op)
                 + _rrect(x0 + 1, y0 + 1, BUTTON - 2, BUTTON - 2, 2, ring)
                 + _rrect(x0 + 2, y0 + 2, BUTTON - 4, BUTTON - 4, 1.5, body)
                 + _glyph(kind, x0, y0, body, 0.4 if disabled else 1))
        doc.raw(f"{prefix}-center", x0, y0, BUTTON, BUTTON, inner)
    return doc.render(LICENSE_NOTE)


def rc(t):
    text = t.color("titlebar.text")
    inactive = t.color("titlebar.text.inactive")

    def rgb(h):
        return ",".join(str(int(h[i:i + 2], 16)) for i in (1, 3, 5))

    return f"""# {LICENSE_NOTE}
# Schlüssel nach aurorae v6.8.4 v2/decorationtheme.cpp; Maße in logischen Pixeln.
[General]
ActiveTextColor={rgb(text)}
InactiveTextColor={rgb(inactive)}
TitleAlignment=Left
TitleVerticalAlignment=Center
Animation=0
DecorationPosition=0

[Layout]
BorderLeft={FRAME}
BorderRight={FRAME}
BorderBottom={FRAME}
TitleEdgeTop=4
TitleEdgeBottom=3
TitleEdgeLeft=4
TitleEdgeRight=6
TitleEdgeTopMaximized=2
TitleEdgeBottomMaximized=2
TitleEdgeLeftMaximized=2
TitleEdgeRightMaximized=2
TitleBorderLeft=3
TitleBorderRight=3
TitleHeight={BUTTON}
ButtonWidth={BUTTON}
ButtonWidthMenu=16
ButtonHeight={BUTTON}
ButtonSpacing=2
ButtonMarginTop=0
ButtonMarginTopMaximized=0
ExplicitButtonSpacer=10
PaddingLeft=0
PaddingRight=0
PaddingTop=0
PaddingBottom=0
"""


METADATA = f"""# {LICENSE_NOTE}
[Desktop Entry]
Name=Luna Blau (XP-Stil)
Name[en]=Luna Blue (XP style)
Comment=Fensterdekoration im Luna-Stil, eigene Nachzeichnung (plasma-xp-overlay)
X-KDE-PluginInfo-Name={THEME}
X-KDE-PluginInfo-Author=plasma-xp-overlay
X-KDE-PluginInfo-License=CC-BY-SA-4.0
X-KDE-PluginInfo-Version=1.0
"""


def build():
    t = load_variant("blue")
    return {
        "metadata.desktop": METADATA,
        f"{THEME}rc": rc(t),
        "decoration.svg": decoration(t),
        "minimize.svg": button(t, "minimize"),
        "maximize.svg": button(t, "maximize"),
        "restore.svg": button(t, "restore"),
        "close.svg": button(t, "close"),
    }


def main(argv):
    check = "--check" in argv
    files = build()
    stale = []
    expected = {OUT / rel for rel in files}
    if OUT.exists():
        for p in OUT.rglob("*"):
            if p.is_file() and p not in expected:
                stale.append(str(p.relative_to(ROOT)) + " (überzählig)")
                if not check:
                    p.unlink()
    for rel, content in files.items():
        path = OUT / rel
        if path.exists() and path.read_text(encoding="utf-8") == content:
            continue
        stale.append(str(path.relative_to(ROOT)))
        if not check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    if check:
        if stale:
            print("Veraltet – bitte tools/make-aurorae.py ausführen:")
            for s in stale:
                print("  " + s)
            return 1
        print("OK: Fensterdekoration ist aktuell.")
        return 0
    print(f"Geschrieben: {len(stale)} Datei(en).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
