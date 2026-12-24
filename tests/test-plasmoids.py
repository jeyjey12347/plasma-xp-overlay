#!/usr/bin/env python3
"""Prüft die eigenen Plasma-Widgets in src/plasmoids/ ohne laufendes Plasma.

- metadata.json: Id = Ordnername, Paket-Typ, Lizenz, deutsche Namen
- QML-Syntax mit qmllint (wenn vorhanden: QMLLINT=… oder pyside6-qmllint im PATH)
- Abzweige von KDE-Code: SPDX-Kopf und Ursprungsvermerk erhalten
- Startmenü: qmldir nennt das Singleton und alle Typen; Texte aus Kickers Übersetzungskatalog
- QML und Plasma-Style passen zusammen: jedes Element/Präfix, das die QML-Dateien
  anfordern, gibt es in den SVGs von src/plasma-style/luna-*

Aufruf: python3 tests/test-plasmoids.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src/plasmoids"
STYLES = sorted((ROOT / "src/plasma-style").glob("luna-*"))
UPSTREAM = "plasma-desktop v6.8.4"

failed = 0
passed = 0


def ok(cond, msg):
    global failed, passed
    if cond:
        passed += 1
    else:
        failed += 1
        print(f"  FAIL  {msg}")


def svg_ids(path):
    return {el.get("id") for el in ET.parse(path).getroot().iter() if el.get("id")}


def find_qmllint():
    env = os.environ.get("QMLLINT")
    if env:
        return env
    for name in ("qmllint6", "qmllint", "pyside6-qmllint"):
        found = shutil.which(name)
        if found:
            return found
    for cand in Path("/usr/lib/qt6/bin/qmllint"), Path(sys.prefix) / "bin/pyside6-qmllint":
        if cand.exists():
            return str(cand)
    return None


def check_metadata(pkg, expect_containment):
    meta = json.loads((pkg / "metadata.json").read_text(encoding="utf-8"))
    kp = meta.get("KPlugin", {})
    ok(kp.get("Id") == pkg.name, f"{pkg.name}: metadata Id = Ordnername")
    ok(meta.get("KPackageStructure") == "Plasma/Applet", f"{pkg.name}: KPackageStructure Plasma/Applet")
    ok(kp.get("License") == "GPL-2.0+", f"{pkg.name}: Lizenz GPL-2.0+ (wie der abgezweigte KDE-Code)")
    ok("Name[de]" in kp and "Description[de]" in kp, f"{pkg.name}: deutscher Name und Beschreibung")
    ok(meta.get("X-Plasma-API-Minimum-Version") == "6.0", f"{pkg.name}: Plasma-6-API")
    is_containment = meta.get("X-Plasma-ContainmentType") == "Panel"
    ok(is_containment == expect_containment, f"{pkg.name}: Containment-Typ {'Panel' if expect_containment else 'keiner'}")
    ok((pkg / "contents/ui/main.qml").is_file(), f"{pkg.name}: contents/ui/main.qml vorhanden")
    ok((pkg / "contents/config/main.xml").is_file(), f"{pkg.name}: contents/config/main.xml vorhanden")
    return meta


def check_fork_headers(pkg):
    for f in sorted((pkg / "contents").rglob("*")):
        if f.suffix not in (".qml", ".js"):
            continue
        text = f.read_text(encoding="utf-8")
        m = re.search(r"SPDX-License-Identifier: (\S+)", text[:1200])
        ok(m is not None and m.group(1) in ("GPL-2.0-or-later", "LGPL-2.0-or-later"),
           f"{f.relative_to(ROOT)}: SPDX-Lizenzkopf (GPL/LGPL-2.0-or-later)")
        if m:
            ok((ROOT / "LICENSES" / f"{m.group(1)}.txt").is_file(), f"LICENSES/{m.group(1)}.txt vorhanden")


def check_qml_syntax(pkg, qmllint):
    for f in sorted((pkg / "contents").rglob("*.qml")):
        r = subprocess.run([qmllint, str(f)], capture_output=True, text=True)
        syntax = [line for line in (r.stdout + r.stderr).splitlines() if "[syntax]" in line]
        ok(not syntax, f"{f.relative_to(ROOT)}: QML-Syntax\n      " + "\n      ".join(syntax))


def main():
    panel = SRC / "org.xpoverlay.panel"
    menu = SRC / "org.xpoverlay.startmenu"
    ok(sorted(p.name for p in SRC.iterdir() if p.is_dir()) == [panel.name, menu.name],
       "src/plasmoids enthält genau die zwei Widgets")

    check_metadata(panel, expect_containment=True)
    meta = check_metadata(menu, expect_containment=False)
    ok("org.kde.plasma.launchermenu" in meta.get("X-Plasma-Provides", []),
       "Startmenü öffnet sich mit der Meta-Taste (X-Plasma-Provides launchermenu)")

    for pkg in (panel, menu):
        check_fork_headers(pkg)
        main_qml = (pkg / "contents/ui/main.qml").read_text(encoding="utf-8")
        ok(f"Abgezweigt von {UPSTREAM}" in main_qml, f"{pkg.name}: Ursprung im Kopf von main.qml vermerkt")
        ok("XP-Overlay:" in main_qml, f"{pkg.name}: Änderungen markiert")

    # Leiste: Anpassungen vorhanden
    pm = (panel / "contents/ui/main.qml").read_text(encoding="utf-8")
    ok("XpTrayBackground {" in pm and "function xpScan()" in pm, "Leiste: Systemabschnitt-Hintergrund eingebaut")
    ok('"org.xpoverlay.startmenu"' in pm and '"org.kde.plasma.systemtray"' in pm,
       "Leiste: erkennt Startmenü und Systemabschnitt an der Plugin-Id")
    co = (panel / "contents/ui/ConfigOverlay.qml").read_text(encoding="utf-8")
    ok("i18nc(" not in co, "Leiste: Bearbeitungsmenü nutzt den Übersetzungskatalog des Originals")

    # Startmenü: Singleton, Typen, Übersetzungen
    ui = menu / "contents/ui"
    qmldir = (ui / "qmldir").read_text(encoding="utf-8")
    ok(re.search(r"^singleton ActionMenu 1\.0 ActionMenu\.qml$", qmldir, re.M) is not None,
       "Startmenü: qmldir meldet ActionMenu als Singleton")
    ok("pragma Singleton" in (ui / "ActionMenu.qml").read_text(encoding="utf-8"), "Startmenü: ActionMenu.qml ist Singleton")
    types = {f.stem for f in ui.glob("*.qml") if f.stem[0].isupper()}
    listed = set(re.findall(r"^(?:singleton )?([A-Z]\w*) 1\.0 \1\.qml$", qmldir, re.M))
    ok(types == listed, f"Startmenü: qmldir nennt alle Typen (fehlt: {sorted(types - listed)}, zu viel: {sorted(listed - types)})")
    for f in list(ui.glob("*.qml")) + [menu / "contents/config/config.qml"]:
        text = f.read_text(encoding="utf-8")
        loose = re.findall(r"\bi18n(?:c|p|cp)?\(", text)
        ok(not loose, f"{f.relative_to(ROOT)}: alle Texte über i18nd*(\"plasma_applet_org.kde.plasma.kicker\", …)")
        for dom in re.findall(r'\bi18nd\w*\("([^"]+)"', text):
            ok(dom == "plasma_applet_org.kde.plasma.kicker", f"{f.relative_to(ROOT)}: Katalog {dom}")
    ok((ui / "code/tools.js").is_file(), "Startmenü: code/tools.js vorhanden")

    # Farben und Symbole des Menüs stammen aus den Tokens
    r = subprocess.run([sys.executable, str(ROOT / "tools/make-startmenu.py"), "--check"], capture_output=True, text=True)
    ok(r.returncode == 0, "Startmenü: XpTheme.qml und Symbole aktuell\n" + r.stdout + r.stderr)
    ok(re.search(r"^singleton XpTheme 1\.0 XpTheme\.qml$", qmldir, re.M) is not None, "Startmenü: XpTheme ist Singleton")
    source = "".join(f.read_text(encoding="utf-8") for f in ui.glob("*.qml"))
    images = {f.name for f in (menu / "contents/images").iterdir()}
    used = set(re.findall(r"([a-z-]+\.svg)\b", source))
    ok(used == images, f"Startmenü: benutzte und vorhandene Symbole gleich (fehlt: {sorted(used - images)}, unbenutzt: {sorted(images - used)})")
    for prop in set(re.findall(r"XpTheme\.(?!qml\b)(\w+)", source)):
        ok(re.search(rf"property \w+ {prop}:", (ui / "XpTheme.qml").read_text(encoding="utf-8")) is not None, f"Startmenü: XpTheme.{prop} gibt es")
    ok("kicker.expanded" not in re.sub(r"/\*.*?\*/", "", source, flags=re.S), "Startmenü: menuOpen statt expanded (Plasma öffnet kein eigenes Popup)")

    # jede benutzte Einstellung ist in main.xml angelegt und umgekehrt
    keys = {e.get("name") for e in ET.parse(menu / "contents/config/main.xml").getroot().iter() if e.tag.endswith("}entry")}
    wanted = set(re.findall(r"configuration\.(\w+)", source)) | set(re.findall(r"\bcfg_(\w+)", source))
    ok(wanted == keys, f"Startmenü: Einstellungen vollständig (fehlt: {sorted(wanted - keys)}, unbenutzt: {sorted(keys - wanted)})")

    # QML ↔ Plasma-Style
    cr = (ui / "CompactRepresentation.qml").read_text(encoding="utf-8")
    ok('imagePath: "widgets/xp-startbutton"' in cr, "Startmenü: Knopf aus widgets/xp-startbutton")
    ok("Plasmoid.CanFillArea" in (ui / "main.qml").read_text(encoding="utf-8"), "Startmenü: volle Leistenhöhe (CanFillArea)")
    tray = (panel / "contents/ui/XpTrayBackground.qml").read_text(encoding="utf-8")
    ok('imagePath: "widgets/xp-tray"' in tray, "Leiste: Hintergrund aus widgets/xp-tray")
    for style in STYLES:
        ids = svg_ids(style / "widgets/xp-startbutton.svg")
        for state in ("normal", "hover", "pressed"):
            for el in (state, "compact-" + state):
                ok(el in ids, f"{style.name}: xp-startbutton hat Element {el}")
        ids = svg_ids(style / "widgets/xp-tray.svg")
        for prefix in ("horizontal", "vertical"):
            ok(f"{prefix}-center" in ids, f"{style.name}: xp-tray hat Präfix {prefix}")

    qmllint = find_qmllint()
    if qmllint:
        for pkg in (panel, menu):
            check_qml_syntax(pkg, qmllint)
    else:
        print("  (übersprungen: QML-Syntax – qmllint fehlt; QMLLINT=… setzen)")

    print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
