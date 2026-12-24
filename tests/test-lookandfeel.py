#!/usr/bin/env python3
"""Prüft Fensterwechsler, Willkommen-Bildschirm, Klänge und globales Design (Phase 7).

Teil 1–3 brauchen nur Python. Teil 4 führt die echten QML-Dateien mit Attrappen aus (PySide6, sonst
übersprungen; QT_PYTHON=… wählt ein Python). Ob KWin und KSplash sie genauso zeigen, zeigt erst die
Abnahme auf dem Zielrechner (docs/TESTING.md, Phase 7).

Aufruf: python3 tests/test-lookandfeel.py
        … --preview ORDNER   zeichnet fensterwechsler.png und willkommen.png (QT_SCALE_FACTOR, XP_TEST_ICONS, XP_TEST_FONTS)
"""
import array
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VARIANTS = {"blue": ("Blue", "", "Luna"), "olive": ("Olive", "-olive", "LunaOlive"), "silver": ("Silver", "-silver", "LunaSilver")}
SUFFIX = VARIANTS[os.environ.get("XP_VARIANT", "blue")][1]      # XP_VARIANT nur für --preview
SWITCHER = ROOT / f"src/kwin/tabbox/luna-switcher{SUFFIX}"
LNF = ROOT / f"src/look-and-feel/org.xpoverlay.luna{SUFFIX}"
sys.path.insert(0, str(ROOT / "tests"))
passed = failed = 0


def ok(cond, msg):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    if not cond:
        print(f"  FAIL  {msg}")


def same(got, want, msg):
    ok(got == want, f"{msg}\n        erwartet: {want}\n        erhalten: {got}")


def packages():
    print("1) Pakete")
    r = subprocess.run([sys.executable, ROOT / "tools/make-lookandfeel.py", "--check"], capture_output=True, text=True)
    ok(r.returncode == 0, "aktuell gegenüber den Tokens: " + r.stdout)
    for variant in VARIANTS:
        package(variant)
    splashes = {(ROOT / f"src/look-and-feel/org.xpoverlay.luna{v[1]}/contents/splash/Splash.qml").read_bytes() for v in VARIANTS.values()}
    same(len(splashes), 1, "Willkommen-Bildschirm ist in allen Varianten derselbe (blau wie in XP)")


def package(variant):
    name, suffix, widgets = VARIANTS[variant]
    switcher, lnf = ROOT / f"src/kwin/tabbox/luna-switcher{suffix}", ROOT / f"src/look-and-feel/org.xpoverlay.luna{suffix}"
    for folder, kind in ((switcher, "KWin/WindowSwitcher"), (lnf, "Plasma/LookAndFeel")):
        meta = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
        same(meta["KPackageStructure"], kind, f"{folder.name}: Paketart")
        same(meta["KPlugin"]["Id"], folder.name, f"{folder.name}: Kennung gleich Ordnername")
        ok("@" not in json.dumps(meta), f"{folder.name}: keine E-Mail-Adresse")
    # Schreibweise wie in den KDE-Paketen: [Datei][Gruppe]
    values, group = {}, None
    for line in (lnf / "contents/defaults").read_text(encoding="utf-8").splitlines():
        if line.startswith("["):
            group = tuple(re.findall(r"\[([^]]+)\]", line))
        elif "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            values[(*group, key)] = value
    # install.sh mit den Werten dieser Variante lesen, so wie die Shell sie einsetzt
    install = (ROOT / "scripts/install.sh").read_text(encoding="utf-8")
    for var, value in (("$scheme", f"Luna{name}"), ("$suffix", suffix), ("$widgets", widgets), ("$variant", variant)):
        install = install.replace(var, value)
    line = re.search(rf'^ +{variant}\) +scheme="(\S+)"; +widgets="(\S+)"; +suffix="(\S*)";', install, flags=re.M)
    same(line and line.groups(), (f"Luna{name}", widgets, suffix), f"{variant}: Namen in install.sh")
    # Die beiden Wege (globales Design und install.sh) müssen dasselbe einstellen
    renamed = {("kwinrc", "WindowSwitcher", "LayoutName"): ("kwinrc", "TabBox", "LayoutName")}
    for where, value in values.items():
        file, *rest = renamed.get(where, where)
        if file in ("Wallpaper", "kcminputrc", "plasmarc") or rest[-1] in ("ColorScheme", "activeFont", "font", "menuFont", "toolBarFont"):
            ok(value.split(",")[0] in install, f"install.sh kennt {value}")
        else:
            ok(re.search(rf'--file {file} --group {re.escape(rest[0])} --key {rest[1]} "?{re.escape(value)}', install), f"install.sh setzt {file}/{'/'.join(rest)}={value}")
    parts = {"luna-icons": "src/icons/luna-icons", f"luna-{variant}": f"src/plasma-style/luna-{variant}", "luna-cursors": "src/cursors/luna-cursors",
             f"luna-switcher{suffix}": f"src/kwin/tabbox/luna-switcher{suffix}", "XP-Meadow": "src/wallpaper/XP-Meadow", f"Luna{name}": f"src/colors/Luna{name}.colors",
             f"__aurorae__svg__Luna{name}": f"src/aurorae/Luna{name}"}
    for part, path in parts.items():
        ok(part in values.values() and (ROOT / path).exists(), f"globales Design verweist auf vorhandenes {part}")
    for f in (switcher / "contents/ui/main.qml", lnf / "contents/splash/Splash.qml"):
        text = f.read_text(encoding="utf-8")
        ok("http" not in text and "file:" not in text, f"{f.name}: lädt nichts nach")


def sounds(folder):
    print("2) Klänge")
    a, b = Path(folder) / "a", Path(folder) / "b"
    for out in (a, b):
        subprocess.run([sys.executable, ROOT / "tools/make-sounds.py", "--out", out], check=True, capture_output=True)
    index = (a / "index.theme").read_text(encoding="utf-8")
    ok("[Sound Theme]\n" in index and "\nDirectories=stereo\n" in index and "[stereo]\nOutputProfile=stereo" in index, "index.theme vollständig")
    ok("Inherits" not in index, "erbt nichts (fehlendes Erbe würde das Theme ungültig machen)")
    files = sorted((a / "stereo").iterdir())
    ok(all((b / "stereo" / f.name).read_bytes() == f.read_bytes() for f in files), "zweimal erzeugt: gleiche Dateien")
    names = {f.stem for f in files}
    # Plasma 6.8.4: plasma_workspace, powerdevil, devicenotifications, oom_notifier, kaccess, timer, kcm_soundtheme
    used = """trash-empty completion-rotation completion-fail completion-success dialog-error-serious dialog-error desktop-login desktop-logout
        dialog-information dialog-warning dialog-error-critical dialog-question bell-window-system device-added device-removed battery-caution
        battery-low battery-full power-plug power-unplug alarm-clock-elapsed message-new-instant message-new-email theme-demo service-login""".split()
    same([n for n in used if n not in names], [], "alle Namen, die Plasma abspielt")
    for f in files:
        if f.is_symlink():
            ok(f.exists() and "/" not in os.readlink(f), f"{f.name}: Verweis im selben Ordner")
            continue
        with wave.open(str(f)) as w:
            same((w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getcomptype()), (2, 2, 44100, "NONE"), f"{f.name}: PCM 16 Bit stereo")
            data = array.array("h", w.readframes(w.getnframes()))
            length = w.getnframes() / 44100
        peak = max(map(abs, data)) / 32767
        ok(0.45 <= peak <= 0.55, f"{f.name}: Lautstärke {peak:.2f}")
        ok(max(map(abs, data[:8])) < 1500 and max(map(abs, data[-8:])) < 100, f"{f.name}: Anfang und Ende ohne Knacken")
        ok(abs(sum(data) / len(data)) < 60, f"{f.name}: kein Gleichanteil")
        ok(length <= (2.5 if f.stem == "desktop-login" else 1.5), f"{f.name}: kurz ({length:.1f} s)")
        ok(math.sqrt(sum(v * v for v in data[:22050]) / 22050) > 300, f"{f.name}: hörbar")


def layout():
    print("3) Leisten-Skript")
    build = (ROOT / "tools/build.sh").read_text(encoding="utf-8")
    ok("org.kde.plasma.desktop-layout.js" in build and "xp-panel.js" in build, "build.sh legt das Leisten-Skript ins globale Design")
    ok("typeof replacePanels" in (ROOT / "src/layout/xp-panel.js").read_text(encoding="utf-8"), "läuft auch ohne den Kopf von apply-layout.sh")


# --- mit Qt -------------------------------------------------------------------------
def qt(preview):
    global mocks
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    data = tempfile.TemporaryDirectory()
    (Path(data.name) / "fonts").mkdir()
    for font in [*(ROOT / "src/fonts/wine-tahoma").glob("*.ttf"), *Path(os.environ.get("XP_TEST_FONTS", "/nonexistent")).glob("*.ttf")]:
        (Path(data.name) / "fonts" / font.name).symlink_to(font)
    os.environ["XDG_DATA_HOME"] = data.name
    from PySide6.QtCore import QAbstractListModel, QLocale, QModelIndex, Qt, QUrl, Slot
    from PySide6.QtGui import QFont, QGuiApplication
    from PySide6.QtQml import QQmlComponent, QQmlEngine
    from PySide6.QtQuick import QQuickItem, QQuickView, QQuickWindow
    from PySide6.QtTest import QTest
    import plasma_mocks as mocks

    class Windows(QAbstractListModel):
        """Wie KWins ClientModel: caption, icon, minimized … und activate(int)."""
        roles = {Qt.ItemDataRole.UserRole + i: n for i, n in enumerate((b"caption", b"desktopName", b"minimized", b"windowId", b"closeable", b"icon"))}

        def __init__(self, rows):
            super().__init__()
            self.rows, self.activated = rows, []

        def rowCount(self, parent=QModelIndex()):
            return 0 if parent.isValid() else len(self.rows)

        def roleNames(self):
            return self.roles

        def data(self, index, role):
            title, icon = self.rows[index.row()]
            return {b"caption": title, b"icon": icon, b"minimized": False, b"closeable": True}.get(self.roles.get(role), "")

        @Slot(int)
        def activate(self, index):
            self.activated.append(index)

    app = QGuiApplication([])
    app.setFont(QFont("Tahoma", 8))
    QLocale.setDefault(QLocale("de_DE"))
    warnings = []

    def walk(item):
        yield item
        for child in item.childItems():
            yield from walk(child)

    def texts(item):
        return [i.property("text") for i in walk(item) if i.metaObject().className().startswith("QQuickText") and i.isVisible()]

    print("4) Fensterwechsler und Willkommen-Bildschirm ausführen")
    engine = QQmlEngine()
    engine.warnings.connect(lambda found: warnings.extend(w.toString() for w in found))
    mocks.install(engine, ROOT / "src/plasmoids/org.xpoverlay.startmenu/contents/config/main.xml", os.environ.get("XP_TEST_ICONS"))
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(SWITCHER / "contents/ui/main.qml")))
    if component.isError():
        ok(False, component.errorString())
        return
    keep = []

    def show(rows, current=1):
        """Ablauf wie TabBoxHandlerPrivate::show(): Modell, Index, dann sichtbar."""
        model, box = Windows(rows), component.create()
        box.setProperty("model", model)
        box.setProperty("currentIndex", current)
        box.setProperty("visible", True)
        QTest.qWait(60)
        window = next((w for w in app.topLevelWindows() if isinstance(w, QQuickWindow) and w.isVisible()), None)
        keep.append((model, box, window))
        return model, box, window

    def hide(box):
        box.setProperty("visible", False)
        QTest.qWait(30)

    names = [("Eigene Dateien", "folder"), ("Firefox – Startseite", "internet-web-browser"), ("Konsole", "utilities-terminal"),
             ("Rechner", "accessories-calculator"), ("Systemeinstellungen", "systemsettings")]
    model, box, window = show(names)
    if preview:
        window.grabWindow().save(str(Path(preview) / "fensterwechsler.png"))
        hide(box)
    else:
        ok(window is not None, "Fenster erscheint")
        same(texts(window.contentItem()), ["Firefox – Startseite"], "Titel des gewählten Fensters")
        same((window.width(), window.x()), (7 * 43 + 26, (1600 - 327 + 1) // 2), "sieben Felder breit, mittig")
        height = window.height()
        box.setProperty("currentIndex", 3)       # weiterer Druck auf Tab: KWin setzt den Index
        same(texts(window.contentItem()), ["Rechner"], "Titel folgt Alt-Tab")
        window.requestActivate()
        QTest.qWait(30)
        for key, want in ((Qt.Key.Key_Right, 4), (Qt.Key.Key_Right, 0), (Qt.Key.Key_Left, 4), (Qt.Key.Key_Down, 4), (Qt.Key.Key_Up, 4)):
            QTest.keyClick(window, key)
            same(box.property("currentIndex"), want, f"Pfeiltaste {key.name}")
        cells = sorted((i for i in walk(window.contentItem()) if i.property("caption")), key=lambda i: i.property("index"))
        same(len(cells), 5, "ein Symbol je Fenster")

        def click(cell):
            QTest.mouseClick(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, cell.mapToScene(cell.boundingRect().center()).toPoint())
            QTest.qWait(20)
        click(cells[2])
        same((box.property("currentIndex"), model.activated), (2, []), "erster Klick wählt aus")
        click(cells[2])
        same(model.activated, [2], "zweiter Klick wechselt zum Fenster")
        hide(box)
        ok(not any(w.isVisible() for w in app.topLevelWindows()), "verschwindet nach dem Loslassen")
        model, box, window = show([(f"Fenster {i}", "folder") for i in range(30)])
        same(window.height(), height + 2 * 43, "höchstens drei Zeilen")
        box.setProperty("currentIndex", 29)
        QTest.qWait(30)
        last = next(i for i in walk(window.contentItem()) if i.property("caption") == "Fenster 29")
        ok(last.mapToScene(last.boundingRect().center()).y() < window.height() - 30, "rollt zum gewählten Fenster")
        hide(box)
        model, box, window = show([("<b>" + "sehr langer Titel " * 20, "folder")], 0)
        shown = next(i for i in walk(window.contentItem()) if str(i.property("text")).startswith("<b>"))
        ok(shown.property("truncated") and shown.width() <= window.width(), "langer Titel wird gekürzt, HTML bleibt Text")
        hide(box)
        model, box, window = show([], 0)
        same(texts(window.contentItem()), ["Keine offenen Fenster"], "ohne Fenster")
        QTest.keyClick(window, Qt.Key.Key_Right)
        hide(box)

    for size in ((1600, 900),) if preview else ((1600, 900), (1280, 1024), (3440, 1440), (640, 480)):
        view = QQuickView()
        view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
        view.engine().warnings.connect(lambda found: warnings.extend(w.toString() for w in found))
        view.resize(*size)
        view.setSource(QUrl.fromLocalFile(str(LNF / "contents/splash/Splash.qml")))
        view.show()
        root = view.rootObject()
        for stage in range(1, 6):
            root.setProperty("stage", stage)
        QTest.qWait(900)
        if preview:
            view.grabWindow().save(str(Path(preview) / "willkommen.png"))
        else:
            same(texts(root), ["Willkommen", "Willkommen"], f"{size}: Schriftzug mit Schatten")
            bar = root.findChild(QQuickItem, "bar")
            corner = bar.mapToScene(bar.boundingRect().bottomRight())
            ok(0 < corner.x() < size[0] and corner.y() < size[1] * 0.87, f"{size}: Balken im Bild")
            first = view.grabWindow()
            QTest.qWait(250)
            ok(first != view.grabWindow(), f"{size}: Balken läuft")
        view.close()
        keep.append(view)
    same(warnings, [], "keine QML-Warnungen")


def main():
    preview = sys.argv[2] if len(sys.argv) == 3 and sys.argv[1] == "--preview" else None
    if preview:
        Path(preview).mkdir(parents=True, exist_ok=True)
    elif "XP_QT_CHILD" not in os.environ:
        packages()
        with tempfile.TemporaryDirectory() as folder:
            sounds(folder)
        layout()
    try:
        import PySide6.QtQuick  # noqa: F401
    except ImportError:
        python = os.environ.get("QT_PYTHON")
        code = 0
        if python and "XP_QT_CHILD" not in os.environ:
            sys.stdout.flush()
            code = subprocess.run([python, *sys.argv], env={**os.environ, "XP_QT_CHILD": "1"}).returncode
        else:
            print("  (übersprungen: Teil 4 – PySide6 fehlt; QT_PYTHON=… setzen)")
        print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen" + (" (dazu Teil 4, siehe oben)" if python else ""))
        return 1 if failed or code else 0
    qt(preview)
    print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen")
    sys.stdout.flush()
    os._exit(1 if failed else 0)       # Qt-Objekte nicht in zufälliger Reihenfolge abbauen


if __name__ == "__main__":
    sys.exit(main())
