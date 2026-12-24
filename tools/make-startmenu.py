#!/usr/bin/env python3
"""Erzeugt Farben und eigene Symbole des XP-Startmenüs aus tokens/luna.json.

Aufruf:
  python3 tools/make-startmenu.py           # schreibt src/plasmoids/org.xpoverlay.startmenu/…
  python3 tools/make-startmenu.py --check   # prüft nur, ob die Dateien aktuell sind

Ergebnis (nicht von Hand bearbeiten):
  contents/ui/XpTheme.qml      Farben, Verläufe und Maße als QML-Singleton
  contents/images/*.svg        eigene Zeichnungen (Schlüssel, Ein/Aus-Zeichen, Pfeile, Benutzerbild);
                               keine Microsoft-Grafiken, nicht nachgezeichnet
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from luna_tokens import ROOT, VARIANTS, load_variant  # noqa: E402

PKG = ROOT / "src/plasmoids/org.xpoverlay.startmenu/contents"
NOTE = "erzeugt von tools/make-startmenu.py, nicht von Hand bearbeiten"

COLORS = {
    "leftBackground": "startmenu.left.background", "rightBackground": "startmenu.right.background",
    "leftText": "startmenu.left.text", "leftSubText": "startmenu.left.subtext", "rightText": "startmenu.right.text",
    "leftSeparator": "startmenu.left.separator", "rightSeparator": "startmenu.right.separator",
    "divider": "startmenu.divider", "accent": "startmenu.accent",
    "border": "startmenu.border", "borderLight": "startmenu.border.light",
    "headerText": "startmenu.header.text", "headerShadow": "startmenu.header.shadow",
    "highlight": "selection.background", "highlightText": "selection.text",
    "pictureBackground": "startmenu.picture.background", "pictureBorder": "startmenu.picture.border",
    "menuBackground": "menu.background", "menuBorder": "menu.border", "inputBorder": "input.border",
}
METRICS = {
    "minimumWidth": "startmenu.width", "headerHeight": "startmenu.header.height", "footerHeight": "startmenu.footer.height",
    "leftRow": "startmenu.left.row", "rightRow": "startmenu.right.row", "pictureSize": "startmenu.picture",
}


def theme():
    """Singleton mit allen Farbvarianten; welche gilt, verrät der aktive Plasma-Stil."""
    variants = {v: load_variant(v) for v in VARIANTS}
    blue = variants["blue"]
    out = ["/*", "    SPDX-FileCopyrightText: 2026 plasma-xp-overlay", "    SPDX-License-Identifier: GPL-2.0-or-later",
           "", f"    {NOTE}", "*/", "pragma Singleton", "", "import QtQuick", "import org.kde.ksvg as KSvg", "", "QtObject {",
           "    id: theme", "",
           "    // Die Plasma-Stile luna-olive und luna-silver tragen im Start-Knopf eine unsichtbare Marke",
           '    property string variant: "blue"',
           "    readonly property KSvg.Svg marker: KSvg.Svg {",
           '        imagePath: "widgets/xp-startbutton"',
           "        onRepaintNeeded: theme.detect()",
           "    }",
           "    Component.onCompleted: detect()", "",
           "    function detect() {",
           f"        variant = {[v for v in VARIANTS if v != 'blue']!r}.find(name => marker.hasElement(\"hint-variant-\" + name)) ?? \"blue\";".replace("'", '"'),
           "    }", "", "    readonly property var palettes: ({"]
    for v, t in variants.items():
        out.append(f"        {v}: {{")
        out += [f'            {k}: "{t.color(token)}",' for k, token in COLORS.items()]
        for name in ("header", "footer"):
            stops = t.gradient(f"startmenu.{name}")
            assert [o for o, _ in stops] == [o for o, _ in blue.gradient(f"startmenu.{name}")], f"{v}: startmenu.{name} braucht dieselben Stellen wie Blau"
            out.append(f"            {name}: [" + ", ".join(f'"{c}"' for _, c in stops) + "],")
        out.append("        },")
    out += ["    })", "    readonly property var palette: palettes[variant]", ""]
    out += [f"    readonly property color {k}: palette.{k}" for k in COLORS]
    out += [""] + [f"    readonly property int {k}: {blue.metric(v)}" for k, v in METRICS.items()]
    for name in ("header", "footer"):
        out += ["", f"    readonly property Gradient {name}Gradient: Gradient {{"]
        out += [f"        GradientStop {{ position: {o}; color: theme.palette.{name}[{i}] }}"
                for i, (o, _) in enumerate(blue.gradient(f"startmenu.{name}"))]
        out += ["    }"]
    return "\n".join(out + ["}", ""])


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
            f"<!-- SPDX-License-Identifier: CC-BY-SA-4.0 – {NOTE} -->\n{body}</svg>\n")


def lin(ident, stops, x2=0, y2=1):
    return (f'<linearGradient id="{ident}" x1="0" y1="0" x2="{x2}" y2="{y2}">'
            + "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops) + "</linearGradient>")


def footer_icon(stops, edge, sign):
    """Glänzender Knopf 24×24 mit hellem Rand wie im Fuß des XP-Menüs."""
    return svg(24, 24, f'<defs>{lin("a", stops, 1, 1)}</defs>\n'
               f'<rect x="0.5" y="0.5" width="23" height="23" rx="3.5" fill="{edge}"/>\n'
               '<rect x="1" y="1" width="22" height="22" rx="3" fill="#FFFFFF" fill-opacity="0.82"/>\n'
               '<rect x="2" y="2" width="20" height="20" rx="2" fill="url(#a)"/>\n'
               '<path d="M2.5 9V4.5a2 2 0 0 1 2-2H19" fill="none" stroke="#FFFFFF" stroke-opacity="0.35"/>\n' + sign)


def triangle(color):
    return svg(4, 7, f'<path d="M0 0L4 3.5L0 7Z" fill="{color}"/>\n')


def daisy():
    petals = "".join(f'<ellipse cx="24" cy="12.5" rx="4.6" ry="9" transform="rotate({a} 24 24)" fill="url(#p)"/>\n'
                     for a in range(0, 360, 36))
    return svg(48, 48, f'<defs>{lin("s", [(0, "#4E9BE8"), (1, "#BFE0FA")])}{lin("p", [(0, "#FFFFFF"), (1, "#DDE6F4")])}'
               '<radialGradient id="c" cx="0.4" cy="0.35" r="0.7"><stop offset="0" stop-color="#FFE46B"/>'
               '<stop offset="1" stop-color="#E39A12"/></radialGradient></defs>\n'
               '<rect width="48" height="48" fill="url(#s)"/>\n'
               '<path d="M0 40Q14 32 27 38T48 35V48H0Z" fill="#58A83A"/>\n'
               f'{petals}<circle cx="24" cy="24" r="6.2" fill="url(#c)"/>\n')


def build():
    power = ('<g fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round">'
             '<path d="M8.7 7.9A6 6 0 1 0 15.3 7.9"/><path d="M12 5.6V12"/></g>\n')
    key = ('<g fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round">'
           '<circle cx="14.8" cy="9.2" r="3.4" stroke-width="2.4"/>'
           '<path d="M12.2 11.8L6.4 17.6M8.6 15.4L10.6 17.4" stroke-width="2.2"/></g>\n')
    files = {
        "ui/XpTheme.qml": theme(),
        "images/logoff.svg": footer_icon([(0, "#F9D67A"), (0.5, "#EDA62E"), (1, "#CF7D0C")], "#8A5A14", key),
        "images/shutdown.svg": footer_icon([(0, "#F0977C"), (0.45, "#DD4B2B"), (1, "#B22A10")], "#7C2412", power),
        "images/all-programs.svg": svg(18, 24, f'<defs>{lin("g", [(0, "#8FE08A"), (0.45, "#3DB83B"), (1, "#1E8C22")])}</defs>\n'
                                       '<path d="M1.5 2.2V21.8L16.6 12Z" fill="url(#g)" stroke="#1C7A22" stroke-width="1.4" stroke-linejoin="round"/>\n'
                                       '<path d="M3.1 5V12.4L13.8 12Z" fill="#FFFFFF" fill-opacity="0.28"/>\n'),
        "images/user.svg": daisy(),
    }
    files["images/arrow.svg"] = triangle("#000000")
    files["images/arrow-selected.svg"] = triangle("#FFFFFF")
    return files


def main():
    files = build()
    existing = {f"images/{p.name}" for p in (PKG / "images").glob("*")}
    extra = existing - set(files)
    if "--check" in sys.argv[1:]:
        stale = [n for n, text in files.items() if not (PKG / n).is_file() or (PKG / n).read_text(encoding="utf-8") != text]
        if stale or extra:
            print("Veraltet – bitte tools/make-startmenu.py ausführen:\n  " + "\n  ".join(stale + sorted(extra)))
            return 1
        print("OK: Startmenü-Farben und -Symbole sind aktuell.")
        return 0
    (PKG / "images").mkdir(exist_ok=True)
    for n in extra:
        (PKG / n).unlink()
    for n, text in files.items():
        (PKG / n).write_text(text, encoding="utf-8")
    print(f"{len(files)} Dateien geschrieben")
    return 0


if __name__ == "__main__":
    sys.exit(main())
