#!/usr/bin/env python3
"""Erzeugt den Plasma-Style (Taskleiste, Task-Knöpfe, Popups, Tooltips) aus tokens/luna.json.

Aufruf:
  python3 tools/make-plasma-style.py           # schreibt src/plasma-style/luna-<variante>/
  python3 tools/make-plasma-style.py --check   # prüft nur, ob die Dateien aktuell sind

Ergebnis liegt im Git (Text-SVGs, gut im Diff). Nicht von Hand bearbeiten.

Was Plasma 6.8.4 wo nimmt (im Quelltext nachgelesen, siehe docs/DECISIONS.md):
  widgets/panel-background        Taskleiste (durchscheinend / mit Unschärfe)
  solid/widgets/panel-background  Taskleiste, wenn sie deckend ist (unser Layout)
  widgets/tasks                   Task-Knöpfe: normal, hover, focus, attention, minimized
  dialogs/background (+ solid/)   Popups aus der Taskleiste
  widgets/tooltip                 Tooltips der Taskleiste – Text in Window-Farbe (weiß)
  solid/widgets/tooltip           Tooltips in Popups – Text in Tooltip-Farbe (schwarz)
  widgets/viewitem                Hervorhebung von Listeneinträgen in Popups
  colors                          Farben für alles, was Plasma selbst zeichnet
Alles andere übernimmt Plasma aus Breeze und färbt es mit unserer colors-Datei ein.
"""
import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from luna_tokens import ROOT, VARIANTS, load_variant, mix  # noqa: E402
from svgframe import Band, Fill, Ring, SvgDoc  # noqa: E402

_spec = importlib.util.spec_from_file_location("gen_colors", ROOT / "tools" / "gen-colors.py")
gen_colors = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen_colors)

OUT_BASE = ROOT / "src" / "plasma-style"
BUILT_VARIANTS = ("blue",)   # Oliv und Silber folgen nach der Abnahme von Blau
DISPLAY = {
    "blue": ("Luna Blue", "Luna Blau"),
    "olive": ("Luna Olive Green", "Luna Olivgrün"),
    "silver": ("Luna Silver", "Luna Silber"),
}
LICENSE_NOTE = "SPDX-License-Identifier: CC-BY-SA-4.0 – erzeugt von tools/make-plasma-style.py, nicht von Hand bearbeiten"
WHITE, BLACK = "#FFFFFF", "#000000"

# Größen der Vorlagen (logische Pixel); KSvg streckt Mitte und Ränder
TASK = dict(w=48, h=26, borders=(4, 4, 4, 4), radius=3, margins=(3, 5, 3, 5))
PANEL = dict(w=64, h=30, borders=(2, 2, 2, 2), margins=(2, 2, 2, 2))
DIALOG = dict(w=64, h=64, borders=(6, 6, 6, 6), radius=4, margins=(6, 6, 6, 6))
SHADOW = dict(w=48, h=48, size=8)
TOOLTIP = dict(w=40, h=30, borders=(4, 4, 4, 4), radius=3, margins=(4, 6, 4, 6))
VIEWITEM = dict(w=32, h=24, borders=(3, 3, 3, 3), radius=2)


def grad(doc, t, name, y0, h):
    return doc.linear_gradient(t.gradient(name), y1=y0, y2=y0 + h)


# --- Taskleiste ------------------------------------------------------------------
def panel_background(t):
    doc = SvgDoc()
    p = PANEL
    dark, light = t.color("taskbar.edge.dark"), t.color("taskbar.edge.light")

    def layers(x0, y0):
        return [
            Fill(grad(doc, t, "taskbar.background", y0, p["h"])),
            # Kante zur Bildschirmmitte: dunkle Linie außen, helle Linie innen.
            # Plasma blendet die Kanten am Bildschirmrand aus, so passt das an jedem Rand.
            Band("top", 0, 1, dark), Band("top", 1, 1, light),
            Band("bottom", 0, 1, dark), Band("bottom", 1, 1, light, opacity=0.6),
            Band("left", 0, 1, dark), Band("left", 1, 1, light, opacity=0.6),
            Band("right", 0, 1, dark), Band("right", 1, 1, light, opacity=0.6),
        ]

    doc.frame("", p["w"], p["h"], p["borders"], 0, None, margins=p["margins"], gradient_factory=layers)
    doc.flag("hint-stretch-borders")
    return doc.render(LICENSE_NOTE)


# --- Task-Knöpfe -----------------------------------------------------------------
def tasks(t):
    doc = SvgDoc()
    k = TASK
    border, focus_border = t.color("task.border"), t.color("task.focus.border")
    states = {
        "normal": ("task.normal", border, "light"),
        "minimized": ("task.normal", border, "light"),   # XP zeigte minimierte wie inaktive
        "hover": ("task.hover", border, "light"),
        "focus": ("task.focus", focus_border, "shadow"),
        "attention": ("task.attention", "#9A4A08", "light"),
    }
    for prefix, (gname, edge, relief) in states.items():
        def layers(x0, y0, gname=gname, edge=edge, relief=relief):
            out = [Fill(grad(doc, t, gname, y0, k["h"])), Ring(0, 1, edge)]
            if relief == "light":
                out.append(Ring(1, 1, WHITE, opacity=0.28, sides="tl"))
            else:   # eingedrückt: Schatten oben links
                out.append(Ring(1, 1, BLACK, opacity=0.3, sides="tl"))
            return out
        doc.frame(prefix, k["w"], k["h"], k["borders"], k["radius"], None,
                  margins=k["margins"], gradient_factory=layers)
    # Fortschrittsanzeige (z. B. Download): grüne XP-Fortschrittsfarbe, halbtransparent
    doc.frame("progress", k["w"], k["h"], k["borders"], k["radius"], None,
              gradient_factory=lambda x0, y0: [Fill(grad(doc, t, "progressbar.chunk", y0, k["h"]), opacity=0.55)])
    doc.flag("hint-stretch-borders")
    return doc.render(LICENSE_NOTE)


# --- Popups ----------------------------------------------------------------------
def _shadow(doc, prefix="shadow"):
    s = SHADOW["size"]
    rings = [Ring(i, 1, BLACK, opacity=round(0.11 * ((i + 1) / s) ** 2.2, 3)) for i in range(s)]
    doc.frame(prefix, SHADOW["w"], SHADOW["h"], (s, s, s, s), s, rings,
              pieces=("topleft", "top", "topright", "left", "right", "bottomleft", "bottom", "bottomright"))


def dialog_background(t):
    doc = SvgDoc()
    d = DIALOG

    def layers(x0, y0):
        return [
            Fill(grad(doc, t, "dialog.background", y0, d["h"])),
            Ring(0, 1, t.color("dialog.border")),
            Ring(1, 1, WHITE, opacity=0.3, sides="t"),
        ]

    doc.frame("", d["w"], d["h"], d["borders"], d["radius"], None, margins=d["margins"], gradient_factory=layers)
    _shadow(doc)
    doc.flag("hint-stretch-borders")
    return doc.render(LICENSE_NOTE)


def tooltip_panel(t):
    """Tooltips der Taskleiste: Plasma schreibt sie in der Window-Farbe (weiß) → blau wie die Popups."""
    doc = SvgDoc()
    k = TOOLTIP

    def layers(x0, y0):
        return [Fill(grad(doc, t, "dialog.background", y0, k["h"])), Ring(0, 1, t.color("dialog.border"))]

    doc.frame("", k["w"], k["h"], k["borders"], k["radius"], None, margins=k["margins"], gradient_factory=layers)
    _shadow(doc)
    doc.flag("hint-stretch-borders")
    return doc.render(LICENSE_NOTE)


def tooltip_popup(t):
    """Tooltips in Popups (Plasma-Komponenten): Tooltip-Farben → XP-Gelb mit schwarzem Rand."""
    doc = SvgDoc()
    k = TOOLTIP
    doc.frame("", k["w"], k["h"], (3, 3, 3, 3), 0,
              [Fill(t.color("tooltip.background")), Ring(0, 1, t.color("tooltip.text"))],
              margins=(3, 5, 3, 5))
    _shadow(doc)
    doc.flag("hint-stretch-borders")
    return doc.render(LICENSE_NOTE)


def viewitem(t):
    doc = SvgDoc()
    v = VIEWITEM
    states = {"normal": (0.0, 0.0), "hover": (0.16, 0.45), "selected": (0.26, 0.6), "selected+hover": (0.32, 0.7)}
    for prefix, (fill_op, ring_op) in states.items():
        doc.frame(prefix, v["w"], v["h"], v["borders"], v["radius"],
                  [Fill(WHITE, opacity=fill_op), Ring(0, 1, WHITE, opacity=ring_op)])
    doc.flag("hint-stretch-borders")
    return doc.render(LICENSE_NOTE)


# --- Farben ----------------------------------------------------------------------
def colors_file(t, variant):
    """colors des Plasma-Styles. Taskleiste, Popups und Taskleisten-Tooltips teilen sich in
    Plasma 6 die Farbgruppe Window → weiße Schrift auf Blau. Nur Tooltip bleibt XP-gelb."""
    cs = gen_colors.color_set
    fg = t.color("taskbar.text")
    panel_bg = t.gradient_at("taskbar.background", 0.5)
    dialog_bg = t.gradient_at("dialog.background", 0.5)
    button_bg = t.gradient_at("task.normal", 0.5)
    sel_bg, sel_fg = t.color("selection.background"), t.color("selection.text")
    title_mid, title_fg = t.gradient_at("titlebar.active", 0.5), t.color("titlebar.text")
    comp_bg = gen_colors.readable(title_mid, title_fg, BLACK, 4.5)
    sets = {
        "Button": cs(t, button_bg, mix(button_bg, WHITE, 0.15), fg, on_dark=True),
        "Complementary": cs(t, comp_bg, mix(comp_bg, title_fg, 0.15), title_fg, on_dark=True),
        "Header": cs(t, dialog_bg, mix(dialog_bg, WHITE, 0.1), fg, on_dark=True),
        "Selection": cs(t, sel_bg, mix(sel_bg, WHITE, 0.2), sel_fg, on_dark=True),
        "Tooltip": cs(t, t.color("tooltip.background"), t.color("tooltip.background"), t.color("tooltip.text")),
        "View": cs(t, dialog_bg, mix(dialog_bg, WHITE, 0.08), fg, on_dark=True),
        "Window": cs(t, panel_bg, mix(panel_bg, WHITE, 0.1), fg, on_dark=True),
    }
    lines = [f"# {LICENSE_NOTE}", ""]
    lines += ["[ColorEffects:Disabled]", "Color=56,56,56", "ColorAmount=0", "ColorEffect=0",
              "ContrastAmount=0.55", "ContrastEffect=1", "IntensityAmount=0", "IntensityEffect=0", ""]
    for name, values in sets.items():
        lines.append(f"[Colors:{name}]")
        lines += [f"{k}={gen_colors.kde(v)}" for k, v in values.items()]
        lines.append("")
    name_en, name_de = DISPLAY[variant]
    lines += ["[General]", f"Name={name_en}", f"Name[de]={name_de}", ""]
    return "\n".join(lines)


def metadata(variant):
    name_en, name_de = DISPLAY[variant]
    data = {
        "KPackageStructure": "Plasma/Theme",
        "KPlugin": {
            "Authors": [{"Name": "plasma-xp-overlay"}],
            "Category": "",
            "Description": "Taskbar and popups in the style of Windows XP Luna (own drawing, no Microsoft files)",
            "Description[de]": "Taskleiste und Popups im Stil von Windows XP Luna (eigene Zeichnung, keine Microsoft-Dateien)",
            "EnabledByDefault": True,
            "Id": f"luna-{variant}",
            "License": "CC-BY-SA-4.0",
            "Name": name_en,
            "Name[de]": name_de,
            "Version": "0.2",
            "Website": "https://github.com/jeyjey12347/plasma-xp-overlay",
        },
        "X-Plasma-API": "5.0",
    }
    return json.dumps(data, indent=4, ensure_ascii=False) + "\n"


PLASMARC = f"""# {LICENSE_NOTE}
# Deckend wie im XP-Original: keine Unschärfe, kein Kontrasteffekt, keine adaptive Transparenz.
[ContrastEffect]
enabled=false

[BlurBehindEffect]
enabled=false

[AdaptiveTransparency]
enabled=false
"""


def build(variant):
    t = load_variant(variant)
    panel = panel_background(t)
    dialog = dialog_background(t)
    return {
        "metadata.json": metadata(variant),
        "plasmarc": PLASMARC,
        "colors": colors_file(t, variant),
        "widgets/panel-background.svg": panel,
        "solid/widgets/panel-background.svg": panel,
        "widgets/tasks.svg": tasks(t),
        "dialogs/background.svg": dialog,
        "solid/dialogs/background.svg": dialog,
        "widgets/tooltip.svg": tooltip_panel(t),
        "solid/widgets/tooltip.svg": tooltip_popup(t),
        "widgets/viewitem.svg": viewitem(t),
    }


def main(argv):
    check = "--check" in argv
    stale = []
    for variant in BUILT_VARIANTS:
        out = OUT_BASE / f"luna-{variant}"
        files = build(variant)
        expected = {out / rel for rel in files}
        if out.exists():
            extra = [p for p in out.rglob("*") if p.is_file() and p not in expected]
            if extra:
                stale += [str(p.relative_to(ROOT)) + " (überzählig)" for p in extra]
                if not check:
                    for p in extra:
                        p.unlink()
        for rel, content in files.items():
            path = out / rel
            if path.exists() and path.read_text(encoding="utf-8") == content:
                continue
            stale.append(str(path.relative_to(ROOT)))
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
    if check:
        if stale:
            print("Veraltet – bitte tools/make-plasma-style.py ausführen:")
            print("\n".join(f"  {s}" for s in stale))
            return 1
        print("OK: Plasma-Style ist aktuell.")
        return 0
    print(f"Geschrieben: {len(stale)} Datei(en)." if stale else "Nichts zu tun, alles aktuell.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
