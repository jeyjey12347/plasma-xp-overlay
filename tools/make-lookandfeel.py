#!/usr/bin/env python3
"""Erzeugt Fensterwechsler (Alt-Tab), Willkommen-Bildschirm und globales Design aus tokens/luna.json.

Aufruf:
  python3 tools/make-lookandfeel.py           # schreibt src/kwin/… und src/look-and-feel/…
  python3 tools/make-lookandfeel.py --check   # prüft nur, ob die Dateien aktuell sind

  src/kwin/tabbox/luna-switcher[-olive|-silver]/          Paket KWin/WindowSwitcher
  src/look-and-feel/org.xpoverlay.luna[-olive|-silver]/   Paket Plasma/LookAndFeel (defaults, Splash.qml, Vorschau-SVG)
Der Willkommen-Bildschirm ist in allen Varianten blau wie in XP.

tools/build.sh ergänzt daraus die Vorschaubilder (PNG) und das Leisten-Skript src/layout/xp-panel.js.
Schnittstellen geprüft an KWin und plasma-workspace v6.8.4: tabbox/tabboxhandler.cpp,
tabbox/switcheritem.h, ksplash/ksplashqml/, libklookandfeel/klookandfeelmanager.cpp.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from luna_tokens import ROOT, VARIANTS, load_variant  # noqa: E402

SUFFIX = {"blue": "", "olive": "-olive", "silver": "-silver"}   # Blau hat keinen Zusatz
NAMES = {"blue": ("Luna (XP)", "Luna (XP)"), "olive": ("Luna Olive Green (XP)", "Luna Olivgrün (XP)"), "silver": ("Luna Silver (XP)", "Luna Silber (XP)")}
NOTE = "erzeugt von tools/make-lookandfeel.py, nicht von Hand bearbeiten"
HEAD = f"""/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    {NOTE}
*/
"""
UI_FONT = "Tahoma,8,-1,5,400,0,0,0,0,0,0,0,0,0,0,1"


def defaults(variant):
    """Werte wie in scripts/install.sh; tests/test-lookandfeel.py vergleicht beide."""
    name, suffix = VARIANTS[variant], SUFFIX[variant]
    return [
        ("kdeglobals", "KDE", {"widgetStyle": "kvantum"}),
        ("kdeglobals", "General", {"ColorScheme": f"Luna{name}", "font": UI_FONT, "menuFont": UI_FONT, "toolBarFont": UI_FONT,
                                   "smallestReadableFont": UI_FONT.replace("Tahoma,8", "Tahoma,7")}),
        ("kdeglobals", "WM", {"activeFont": "Fira Sans,10,-1,5,700,0,0,0,0,0,0,0,0,0,0,1"}),
        ("kdeglobals", "Icons", {"Theme": "luna-icons"}),
        ("plasmarc", "Theme", {"name": f"luna-{variant}"}),
        ("kcminputrc", "Mouse", {"cursorTheme": "luna-cursors"}),
        ("kwinrc", "org.kde.kdecoration2", {"library": "org.kde.kwin.aurorae.v2", "theme": f"__aurorae__svg__Luna{name}", "BorderSize": "Tiny"}),
        ("kwinrc", "WindowSwitcher", {"LayoutName": f"luna-switcher{suffix}"}),
        ("ksplashrc", "KSplash", {"Theme": f"org.xpoverlay.luna{suffix}"}),
    ]


def ini(sections):
    return f"# {NOTE}\n" + "".join(
        "\n" + (f"[{file}][{group}]\n" if group else f"[{file}]\n") + "".join(f"{k}={v}\n" for k, v in keys.items())
        for file, group, keys in sections)


def metadata(structure, ident, name, name_de, text, text_de, **extra):
    return json.dumps({
        "KPackageStructure": structure,
        "KPlugin": {"Authors": [{"Name": "plasma-xp-overlay"}], "Description": text, "Description[de]": text_de,
                    "Id": ident, "License": "GPL-2.0-or-later", "Name": name, "Name[de]": name_de, "Version": "0.7",
                    "Website": "https://github.com/jeyjey12347/plasma-xp-overlay"}, **extra}, ensure_ascii=False, indent=4) + "\n"


def switcher(t):
    c, m = t.color, t.metric
    return HEAD + f"""import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.kwin as KWin
import org.kde.plasma.core as PlasmaCore

KWin.TabBoxSwitcher {{
    id: tabBox

    // Das Fenster entsteht erst beim Anzeigen (wie bei den Umschaltern von KDE)
    Instantiator {{
        active: tabBox.visible
        delegate: SwitcherDialog {{ }}
    }}

    component SwitcherDialog: PlasmaCore.Dialog {{
        location: PlasmaCore.Types.Floating
        backgroundHints: PlasmaCore.Dialog.NoBackground
        flags: Qt.ToolTip | Qt.X11BypassWindowManagerHint
        visible: tabBox.visible
        x: tabBox.screenGeometry.x + Math.round((tabBox.screenGeometry.width - box.width) / 2)
        y: tabBox.screenGeometry.y + Math.round((tabBox.screenGeometry.height - box.height) / 2)

        mainItem: Rectangle {{
            id: box

            readonly property int columns: {m("switcher.columns")}
            readonly property int cell: {m("switcher.cell")}
            readonly property int iconSize: {m("switcher.icon")}
            readonly property int count: icons.count
            readonly property int visibleRows: Math.min({m("switcher.rows")}, Math.max(1, Math.ceil(count / columns)))

            function select(index: int) {{
                if (count > 0) {{
                    tabBox.currentIndex = (index + count) % count;
                }}
            }}

            width: columns * cell + 26
            height: grid.height + caption.height + 34
            color: "{c("window.background")}"
            focus: true

            Keys.onPressed: event => {{
                const step = {{ [Qt.Key_Left]: -1, [Qt.Key_Right]: 1, [Qt.Key_Up]: -box.columns, [Qt.Key_Down]: box.columns }}[event.key];
                if (step !== undefined) {{
                    // Zeilensprung nur, wenn es das Ziel gibt; links und rechts laufen im Kreis
                    const target = tabBox.currentIndex + step;
                    if (Math.abs(step) === 1 || (target >= 0 && target < box.count)) {{
                        box.select(target);
                    }}
                    event.accepted = true;
                }}
            }}

            // Erhabener Rahmen: außen Licht und Dunkelschatten, innen Weiß und Schatten
            Edge {{ anchors.fill: parent; light: "{c("frame.light")}"; dark: "{c("frame.dark")}" }}
            Edge {{ anchors.fill: parent; anchors.margins: 1; light: "#FFFFFF"; dark: "{c("menu.border")}" }}

            Item {{
                id: grid
                anchors.top: parent.top
                anchors.topMargin: 13
                anchors.horizontalCenter: parent.horizontalCenter
                width: Math.min(box.columns, Math.max(1, box.count)) * box.cell
                height: box.visibleRows * box.cell

                GridView {{
                    id: icons
                    anchors.fill: parent
                    cellWidth: box.cell
                    cellHeight: box.cell
                    clip: true
                    interactive: false
                    highlightMoveDuration: 0
                    model: tabBox.model
                    currentIndex: tabBox.currentIndex
                    onCurrentIndexChanged: positionViewAtIndex(currentIndex, GridView.Contain)

                    delegate: Item {{
                        id: entry
                        required property int index
                        required property string caption
                        required property var icon

                        width: box.cell
                        height: box.cell
                        Accessible.role: Accessible.ListItem
                        Accessible.name: caption

                        Kirigami.Icon {{
                            anchors.centerIn: parent
                            width: box.iconSize
                            height: box.iconSize
                            source: entry.icon
                        }}
                        Rectangle {{
                            anchors.fill: parent
                            visible: entry.GridView.isCurrentItem
                            color: "transparent"
                            border.width: 2
                            border.color: "{c("selection.background")}"
                        }}
                        TapHandler {{
                            onTapped: {{
                                if (entry.index === tabBox.currentIndex) {{
                                    tabBox.model.activate(entry.index);
                                }} else {{
                                    box.select(entry.index);
                                }}
                            }}
                        }}
                    }}
                }}
            }}

            // Vertieftes Feld mit dem Fenstertitel
            Item {{
                id: caption
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 11
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width - 22
                height: title.implicitHeight + 8

                Edge {{ anchors.fill: parent; light: "{c("menu.border")}"; dark: "#FFFFFF" }}
                Text {{
                    id: title
                    anchors.fill: parent
                    anchors.leftMargin: 5
                    anchors.rightMargin: 5
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideRight
                    maximumLineCount: 1
                    textFormat: Text.PlainText
                    color: "{c("window.text")}"
                    font.family: "Tahoma"
                    font.pointSize: 8
                    text: box.count > 0 ? icons.currentItem?.caption ?? ""
                                        : Qt.locale().name.startsWith("de") ? "Keine offenen Fenster" : "No open windows"
                }}
            }}
        }}

        onSceneGraphError: () => {{
            // absichtlich leer: sonst beendet Qt Quick bei einem Grafik-Neustart KWin (wie bei KDE)
        }}
    }}

    // Eine Kante: oben und links hell, unten und rechts dunkel
    component Edge: Item {{
        id: edge
        property color light
        property color dark
        Rectangle {{ color: edge.dark; anchors {{ right: parent.right; top: parent.top; bottom: parent.bottom }} width: 1 }}
        Rectangle {{ color: edge.dark; anchors {{ bottom: parent.bottom; left: parent.left; right: parent.right }} height: 1 }}
        Rectangle {{ color: edge.light; anchors {{ left: parent.left; top: parent.top; bottom: parent.bottom; bottomMargin: 1 }} width: 1 }}
        Rectangle {{ color: edge.light; anchors {{ top: parent.top; left: parent.left; right: parent.right; rightMargin: 1 }} height: 1 }}
    }}
}}
"""


def splash(t):
    c = t.color
    chunk = "\n".join(f'                            GradientStop {{ position: {o}; color: "{col}" }}' for o, col in t.gradient("welcome.chunk"))

    def line(color, edge):
        return f"""    Rectangle {{
        anchors.{edge}
        width: parent.width
        height: Math.max(2, Math.round(root.unit * 0.3))
        gradient: Gradient {{
            orientation: Gradient.Horizontal
            GradientStop {{ position: 0; color: "{c("welcome.band")}" }}
            GradientStop {{ position: 0.45; color: "{color}" }}
            GradientStop {{ position: 1; color: "{c("welcome.band")}" }}
        }}
    }}
"""
    return HEAD + f"""import QtQuick
import QtQuick.Shapes

Rectangle {{
    id: root

    // ksplashqml zählt hier hoch (1 bis 6); ab 6 beendet es sich selbst
    property int stage
    // Alle Maße folgen der Bildschirmhöhe
    readonly property real unit: height / 100

    color: "{c("welcome.background")}"

    Shape {{
        anchors.fill: parent
        ShapePath {{
            strokeWidth: -1
            fillGradient: RadialGradient {{
                centerX: root.width * 0.12; centerY: root.height * 0.2
                focalX: centerX; focalY: centerY
                centerRadius: root.height * 0.75
                GradientStop {{ position: 0; color: "{c("welcome.glow")}" }}
                GradientStop {{ position: 1; color: "{c("welcome.background")}" }}
            }}
            startX: 0; startY: 0
            PathLine {{ x: root.width; y: 0 }}
            PathLine {{ x: root.width; y: root.height }}
            PathLine {{ x: 0; y: root.height }}
            PathLine {{ x: 0; y: 0 }}
        }}
    }}

    Rectangle {{ id: top; width: parent.width; height: Math.round(root.unit * 13); color: "{c("welcome.band")}" }}
    Rectangle {{ id: bottom; anchors.bottom: parent.bottom; width: parent.width; height: top.height; color: "{c("welcome.band")}" }}
{line(c("welcome.line.light"), "top: top.bottom")}{line(c("welcome.line.accent"), "bottom: bottom.top")}
    Item {{
        id: content
        anchors.centerIn: parent
        width: Math.max(greeting.width, bar.width)
        height: greeting.height + root.unit * 5 + bar.height
        opacity: root.stage >= 1 ? 1 : 0
        Behavior on opacity {{ NumberAnimation {{ duration: 250 }} }}

        Text {{
            id: greetingShadow
            x: greeting.x + Math.max(2, root.unit * 0.35)
            y: greeting.y + Math.max(2, root.unit * 0.35)
            text: greeting.text
            font: greeting.font
            color: "{c("welcome.text.shadow")}"
        }}
        Text {{
            id: greeting
            anchors.horizontalCenter: parent.horizontalCenter
            text: Qt.locale().name.startsWith("de") ? "Willkommen" : "Welcome"
            textFormat: Text.PlainText
            color: "{c("welcome.text")}"
            font.family: "Fira Sans"
            font.italic: true
            font.weight: Font.DemiBold
            font.pixelSize: Math.max(24, Math.round(root.unit * 7.5))
        }}

        // Laufender Balken: drei Klötzchen wandern durch eine Rinne
        Rectangle {{
            id: bar
            objectName: "bar"
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            width: Math.round(root.unit * 26)
            height: Math.max(12, Math.round(root.unit * 2))
            radius: height / 4
            color: "{c("welcome.band")}"
            border.width: 1
            border.color: "{c("welcome.line.light")}"

            Item {{
                anchors.fill: parent
                anchors.margins: 3
                clip: true

                Row {{
                    id: chunks
                    readonly property real chunk: parent.height * 1.1
                    spacing: 2
                    height: parent.height
                    NumberAnimation on x {{
                        from: -3 * (chunks.chunk + chunks.spacing)
                        to: bar.width
                        duration: 1800
                        loops: Animation.Infinite
                    }}
                    Repeater {{
                        model: 3
                        Rectangle {{
                            width: chunks.chunk
                            height: chunks.height
                            radius: 1
                            gradient: Gradient {{
{chunk}
                            }}
                        }}
                    }}
                }}
            }}
        }}
    }}
}}
"""


def svg(width, height, defs, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">\n'
            f"<!-- SPDX-License-Identifier: CC-BY-SA-4.0 – {NOTE} -->\n<defs>{defs}</defs>\n{body}</svg>\n")


def grad(ident, stops, x2=0, y2=1):
    return (f'<linearGradient id="{ident}" x1="0" y1="0" x2="{x2}" y2="{y2}">'
            + "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops) + "</linearGradient>")


def previews(t):
    c = t.color
    desk = svg(600, 337, grad("sky", [(0, "#3F7FDB"), (1, "#CFE3F8")]) + grad("hill", [(0, "#8CC63F"), (1, "#3F8A2B")])
               + "".join(grad(i, t.gradient(g)) for i, g in (("bar", "taskbar.background"), ("start", "startbutton.background"),
                                                             ("tray", "tray.background"), ("title", "titlebar.active"))),
               '<rect width="600" height="337" fill="url(#sky)"/>\n'
               '<path d="M0 230Q170 150 340 215T600 190V337H0Z" fill="url(#hill)"/>\n'
               f'<path d="M150 224V60a6 6 0 0 1 6-6H444a6 6 0 0 1 6 6V224Z" fill="{c("window.border")}"/>\n'
               '<path d="M150 74V60a6 6 0 0 1 6-6H444a6 6 0 0 1 6 6V74Z" fill="url(#title)"/>\n'
               f'<rect x="153" y="74" width="294" height="147" fill="{c("window.background")}"/>\n'
               f'<rect x="161" y="92" width="278" height="121" fill="{c("view.background")}" stroke="{c("input.border")}"/>\n'
               f'<rect x="162" y="110" width="276" height="14" fill="{c("selection.background")}"/>\n'
               f'<rect x="432" y="57" width="14" height="14" rx="2" fill="{c("closebutton.normal.mid")}" stroke="#FFFFFF"/>\n'
               '<rect y="319" width="600" height="18" fill="url(#bar)"/>\n'
               '<path d="M0 319H50Q58 328 50 337H0Z" fill="url(#start)"/>\n'
               '<rect x="530" y="319" width="70" height="18" fill="url(#tray)"/>\n')
    glow = (f'<radialGradient id="glow" cx="0.12" cy="0.2" r="0.6"><stop offset="0" stop-color="{c("welcome.glow")}"/>'
            f'<stop offset="1" stop-color="{c("welcome.background")}"/></radialGradient>')
    band = [(0, c("welcome.band")), (1, c("welcome.band"))]
    lines = "".join(grad(i, [band[0], (0.45, c(col)), band[1]], 1, 0) for i, col in (("l", "welcome.line.light"), ("a", "welcome.line.accent")))
    hello = svg(600, 337, glow + lines + grad("chunk", t.gradient("welcome.chunk")),
                '<rect width="600" height="337" fill="url(#glow)"/>\n'
                f'<path d="M0 0H600V44H0ZM0 293H600V337H0Z" fill="{c("welcome.band")}"/>\n'
                '<rect y="44" width="600" height="2" fill="url(#l)"/>\n<rect y="291" width="600" height="2" fill="url(#a)"/>\n'
                f'<rect x="256" y="176" width="88" height="8" rx="2" fill="{c("welcome.band")}" stroke="{c("welcome.line.light")}"/>\n'
                + "".join(f'<rect x="{x}" y="178" width="5" height="4" fill="url(#chunk)"/>\n' for x in (290, 297, 304))
                + f'<text x="300" y="160" text-anchor="middle" font-family="Fira Sans, sans-serif" font-size="26" font-style="italic" '
                  f'font-weight="600" fill="{c("welcome.text")}">Willkommen</text>\n')
    return desk, hello


def build(variant):
    t = load_variant(variant)
    preview, preview_splash = previews(t)
    suffix, (name, name_de) = SUFFIX[variant], NAMES[variant]
    switcher_dir, lnf_dir = f"src/kwin/tabbox/luna-switcher{suffix}", f"src/look-and-feel/org.xpoverlay.luna{suffix}"
    extra, extra_de = ("", "") if variant == "blue" else (f" ({name})", f" ({name_de})")
    return {
        f"{switcher_dir}/metadata.json": metadata(
            "KWin/WindowSwitcher", f"luna-switcher{suffix}", "XP Window Switcher" + extra, "XP-Fensterwechsler" + extra_de,
            "Row of icons with the window title below, in the style of Windows XP",
            "Symbolreihe mit Fenstertitel darunter im Stil von Windows XP"),
        f"{switcher_dir}/contents/ui/main.qml": switcher(t),
        f"{lnf_dir}/metadata.json": metadata(
            "Plasma/LookAndFeel", f"org.xpoverlay.luna{suffix}", name, name_de,
            "Look in the style of Windows XP; own artwork, no Microsoft files",
            "Aussehen im Stil von Windows XP; eigene Grafiken, keine Microsoft-Dateien", **{"X-Plasma-APIVersion": "2"}),
        f"{lnf_dir}/contents/defaults": ini([*defaults(variant), ("Wallpaper", "", {"Image": "XP-Meadow"})]),
        f"{lnf_dir}/contents/layouts/defaults": ini([("kwinrc", "org.kde.kdecoration2", {"ButtonsOnLeft": "M", "ButtonsOnRight": "IAX"})]),
        f"{lnf_dir}/contents/splash/Splash.qml": splash(t),
        f"{lnf_dir}/previews-src/preview.svg": preview,
        f"{lnf_dir}/previews-src/splash.svg": preview_splash,
    }


def main(argv):
    files = {f: text for variant in VARIANTS for f, text in build(variant).items()}
    stale = [f for f, text in files.items() if not (ROOT / f).is_file() or (ROOT / f).read_text(encoding="utf-8") != text]
    extra = [str(p.relative_to(ROOT)) for top in ("src/kwin/tabbox", "src/look-and-feel") for p in (ROOT / top).rglob("*")
             if p.is_file() and p.name != ".gitkeep" and str(p.relative_to(ROOT)) not in files]
    if "--check" in argv:
        if stale or extra:
            print("veraltet:", ", ".join(stale + extra), "– bitte ausführen: python3 tools/make-lookandfeel.py")
            return 1
        print("OK: Fensterwechsler und globales Design sind aktuell.")
        return 0
    for f in stale:
        (ROOT / f).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / f).write_text(files[f], encoding="utf-8")
    print(f"{len(files)} Dateien ({len(stale)} neu)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
