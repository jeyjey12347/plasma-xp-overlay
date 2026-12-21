#!/usr/bin/env python3
"""Erzeugt KDE-Farbschemata (src/colors/Luna<Variante>.colors) aus tokens/luna.json.

Aufruf:
  python3 tools/gen-colors.py            # schreibt alle Varianten
  python3 tools/gen-colors.py --check    # prüft nur, ob die Dateien aktuell sind (Exit 1 = veraltet)
  python3 tools/gen-colors.py --stdout blue

Die .colors-Dateien liegen im Git, damit man Änderungen im Diff sieht. Von Hand
bearbeiten ist zwecklos: der nächste Lauf überschreibt sie.
"""
import sys
from pathlib import Path

from luna_tokens import ROOT, VARIANTS, hex_to_rgb, load_variant, mix

OUT_DIR = ROOT / "src" / "colors"

DISPLAY_NAMES = {
    "blue": ("Luna Blue", "Luna Blau"),
    "olive": ("Luna Olive Green", "Luna Olivgrün"),
    "silver": ("Luna Silver", "Luna Silber"),
}

WHITE = "#FFFFFF"


def luminance(color):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in hex_to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable(color, background, toward, minimum=3.0):
    """Mischt color schrittweise Richtung toward, bis sie auf background lesbar ist."""
    for step in range(101):
        candidate = mix(color, toward, step / 100)
        if contrast(candidate, background) >= minimum:
            return candidate
    return toward


def kde(color):
    """#RRGGBB -> 'r,g,b' (KDE-Format)."""
    return ",".join(str(c) for c in hex_to_rgb(color))


def disabled_contrast_amount(t):
    """KDE blendet deaktivierten Text mit 'ContrastEffect=1' (fade) Richtung Hintergrund.
    Gesucht ist der Anteil, mit dem Fenstertext + Hintergrund am besten disabled.text ergibt."""
    fg, bg, target = t.rgb("window.text"), t.rgb("window.background"), t.rgb("disabled.text")
    ratios = [(d - f) / (b - f) for f, b, d in zip(fg, bg, target) if b != f]
    amount = sum(ratios) / len(ratios) if ratios else 0.65
    return round(max(0.0, min(1.0, amount)), 2)


def color_set(t, background, alternate, foreground, *, on_dark=False, hover=None):
    """Ein [Colors:*]-Abschnitt. on_dark: Linkfarben für dunklen Hintergrund aufhellen."""
    link, visited = t.color("link.text"), t.color("link.visited")
    neg, neu, pos = t.color("status.negative"), t.color("status.neutral"), t.color("status.positive")
    # Links und Statusfarben müssen auf jedem Hintergrund lesbar sein (Kontrast >= 3)
    link, visited, neg, neu, pos = (readable(c, background, foreground) for c in (link, visited, neg, neu, pos))
    return {
        "BackgroundAlternate": alternate,
        "BackgroundNormal": background,
        "DecorationFocus": t.color("selection.background") if not on_dark else foreground,
        "DecorationHover": hover or mix(t.color("selection.background"), WHITE, 0.4),
        "ForegroundActive": t.color("selection.background") if not on_dark else foreground,
        "ForegroundInactive": t.color("secondary.text") if not on_dark else mix(foreground, background, 0.3),
        "ForegroundLink": link,
        "ForegroundNegative": neg,
        "ForegroundNeutral": neu,
        "ForegroundNormal": foreground,
        "ForegroundPositive": pos,
        "ForegroundVisited": visited,
    }


def build(variant):
    t = load_variant(variant)
    name_en, name_de = DISPLAY_NAMES[variant]
    scheme_id = f"Luna{VARIANTS[variant]}"

    win_bg = t.color("window.background")
    win_fg = t.color("window.text")
    view_bg = t.color("view.background")
    sel_bg = t.color("selection.background")
    sel_fg = t.color("selection.text")
    button_bg = t.gradient_at("button.background", 0.86)
    title_mid = t.gradient_at("titlebar.active", 0.5)
    title_fg = t.color("titlebar.text")
    # dunkel = heller Text auf der Titelleiste (Blau, Oliv); Silber hat dunklen Text
    complementary_dark = luminance(title_fg) > luminance(title_mid)
    # "Complementary" (Sperrbildschirm, Abmelden, OSD) braucht gut lesbaren Text:
    # Titelfarbe so weit abdunkeln bzw. aufhellen, bis Kontrast >= 4.5
    comp_bg = readable(title_mid, title_fg, "#000000" if complementary_dark else WHITE, 4.5)

    sections = {}
    sections["ColorEffects:Disabled"] = {
        "Color": "56,56,56",
        "ColorAmount": "0",
        "ColorEffect": "0",
        "ContrastAmount": f"{disabled_contrast_amount(t)}",
        "ContrastEffect": "1",
        "IntensityAmount": "0",
        "IntensityEffect": "0",
    }
    sections["ColorEffects:Inactive"] = {
        "ChangeSelectionColor": "true",
        "Color": "112,111,110",
        "ColorAmount": "0.025",
        "ColorEffect": "2",
        "ContrastAmount": "0.1",
        "ContrastEffect": "2",
        "Enable": "false",
        "IntensityAmount": "0",
        "IntensityEffect": "0",
    }
    sets = {
        "Button": color_set(t, button_bg, win_bg, win_fg, hover=t.color("button.hover.glow")),
        "Complementary": color_set(t, comp_bg, mix(comp_bg, title_fg, 0.15), title_fg,
                                   on_dark=complementary_dark),
        "Header": color_set(t, win_bg, mix(win_bg, WHITE, 0.3), win_fg),
        "Selection": color_set(t, sel_bg, mix(sel_bg, WHITE, 0.2), sel_fg, on_dark=True),
        "Tooltip": color_set(t, t.color("tooltip.background"), t.color("tooltip.background"),
                             t.color("tooltip.text")),
        "View": color_set(t, view_bg, t.color("view.background.alternate"), win_fg),
        "Window": color_set(t, win_bg, mix(win_bg, WHITE, 0.3), win_fg),
    }
    for set_name, values in sets.items():
        sections[f"Colors:{set_name}"] = {k: kde(v) for k, v in values.items()}

    sections["General"] = {
        "ColorScheme": scheme_id,
        "Name": name_en,
        "Name[de]": name_de,
        "shadeSortColumn": "true",
    }
    sections["KDE"] = {"contrast": "4"}
    sections["WM"] = {
        "activeBackground": kde(title_mid),
        "activeBlend": kde(t.gradient_at("titlebar.active", 0.9)),
        "activeForeground": kde(title_fg),
        "inactiveBackground": kde(t.gradient_at("titlebar.inactive", 0.0)),
        "inactiveBlend": kde(t.gradient_at("titlebar.inactive", 1.0)),
        "inactiveForeground": kde(t.color("titlebar.text.inactive")),
    }

    lines = [
        "# Erzeugt von tools/gen-colors.py aus tokens/luna.json – nicht von Hand bearbeiten.",
        "# SPDX-License-Identifier: GPL-2.0-or-later",
        "",
    ]
    for section, values in sections.items():
        lines.append(f"[{section}]")
        lines.extend(f"{k}={v}" for k, v in values.items())
        lines.append("")
    return scheme_id, "\n".join(lines)


def main(argv):
    if len(argv) >= 2 and argv[0] == "--stdout":
        print(build(argv[1])[1], end="")
        return 0
    check = argv[:1] == ["--check"]
    stale = []
    for variant in VARIANTS:
        scheme_id, text = build(variant)
        path = OUT_DIR / f"{scheme_id}.colors"
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(path.name)
        else:
            OUT_DIR.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"geschrieben: {path.relative_to(ROOT)}")
    if check:
        if stale:
            print("VERALTET (bitte python3 tools/gen-colors.py ausführen): " + ", ".join(stale), file=sys.stderr)
            return 1
        print("OK: alle Farbschemata sind aktuell.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
