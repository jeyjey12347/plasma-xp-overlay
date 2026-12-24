#!/usr/bin/env python3
"""Führt das XP-Startmenü mit Attrappen der Plasma-Module aus und prüft sein Verhalten.

Geladen werden die echten QML-Dateien aus src/plasmoids/org.xpoverlay.startmenu/. Die Module
org.kde.* sind nachgebildet (tests/plasma_mocks.py, tests/mocks/); es wird kein Programm
gestartet und keine Sitzung beendet. Ob es im echten Plasma genauso läuft, zeigt erst die
Abnahme auf dem Zielrechner (docs/TESTING.md, Phase 5).

Aufruf: python3 tests/test-startmenu.py              (QT_PYTHON=… für ein Python mit PySide6)
        … --preview DATEI.png [--search|--programs] [--variant olive|silver]  zeichnet das Menü, statt zu prüfen
          Symbole aus XP_TEST_ICONS=<Icon-Theme>[:<Ersatz-Theme>], weitere Schriften aus XP_TEST_FONTS=<Ordner>,
          Größe über QT_SCALE_FACTOR
"""
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "src/plasmoids/org.xpoverlay.startmenu/contents"

try:
    import PySide6.QtQuick  # noqa: F401
except ImportError:
    python = os.environ.get("QT_PYTHON")
    if python and "XP_QT_CHILD" not in os.environ:
        sys.exit(subprocess.run([python, *sys.argv], env={**os.environ, "XP_QT_CHILD": "1"}).returncode)
    print("  (übersprungen: Startmenü-Verhalten – PySide6 fehlt; QT_PYTHON=… setzen)")
    print("Ergebnis: 0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)

os.environ["QT_QPA_PLATFORM"] = "offscreen"
# Die mitgelieferte Schrift benutzen, wie nach install.sh
data = tempfile.TemporaryDirectory()
(Path(data.name) / "fonts").mkdir()
for font in [*(ROOT / "src/fonts/wine-tahoma").glob("*.ttf"), *Path(os.environ.get("XP_TEST_FONTS", "/nonexistent")).glob("*.ttf")]:
    (Path(data.name) / "fonts" / font.name).symlink_to(font)
os.environ["XDG_DATA_HOME"] = data.name

import shiboken6  # noqa: E402
from PySide6.QtCore import QLocale, QPoint, QPointF, Qt, QUrl  # noqa: E402
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtQml import QQmlComponent, QQmlEngine, QQmlExpression, qmlContext  # noqa: E402
from PySide6.QtQuick import QQuickWindow  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

sys.path.insert(0, str(ROOT / "tests"))
import plasma_mocks as mocks  # noqa: E402

passed = failed = 0
warnings = []
K = Qt.Key


def ok(cond, msg):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        print(f"  FAIL  {msg}")


def same(got, want, msg):
    ok(got == want, f"{msg}\n        erwartet: {want}\n        erhalten: {got}")


class Desk:
    """Leiste mit Start-Knopf plus ein fremdes Fenster."""

    def __init__(self, engine, plasmoid):
        self.engine, self.plasmoid = engine, plasmoid
        component = QQmlComponent(engine, QUrl.fromLocalFile(str(PKG / "ui/main.qml")))
        if component.errors():
            sys.exit("\n".join(e.toString() for e in component.errors()))
        self.component = component
        self.root = component.create()
        QQmlEngine.setObjectOwnership(self.root, QQmlEngine.ObjectOwnership.CppOwnership)
        self.panel = QQuickWindow()
        self.panel.resize(1600, 30)
        self.root.setParentItem(self.panel.contentItem())
        self.panel.show()
        self.other = QQuickWindow()
        self.other.show()
        QTest.qWait(50)
        self.window = self.root.property("button").property("menuWindow")
        mocks.LOG.clear()

    def js(self, code):
        """Wertet einen Ausdruck im Zusammenhang des Menüfensters aus (menu, kickerModel, kicker)."""
        x = QQmlExpression(qmlContext(self.window), self.window, f"(menu => ({code}))(mainItem)")
        value = x.evaluate()
        if x.hasError():
            raise RuntimeError(x.error().toString())
        return value[0] if isinstance(value, tuple) else value

    def titles(self, name):
        return [t or None for t in self.js(f"kickerModel.{name}.map(e => e ? e.title : '').join('|')").split("|")] \
            if self.js(f"kickerModel.{name}.length") else []

    def open(self, is_open=True):
        if self.root.property("menuOpen") != is_open:
            self.plasmoid.activated.emit()
        QTest.qWait(30)
        mocks.LOG.clear()

    def is_open(self):
        return bool(self.root.property("menuOpen")) and self.window.isVisible()

    def key(self, *keys, window=None):
        for k in keys:
            if isinstance(k, str):
                for char in k:
                    QTest.keyClick(window or self.window, char)
            else:
                QTest.keyClick(window or self.window, k)
        QTest.qWait(10)

    def current(self):
        return self.js("menu.current?.entry.title ?? ''")

    def point(self, title, dx=20):
        """Mitte einer Zeile oder eines Knopfs in Fensterkoordinaten."""
        p = self.js("(() => { const find = i => { if (i.entry?.title === '%s' && i.selectRequested) return i;"
                    " for (const c of i.children) { const f = find(c); if (f) return f; } return null; };"
                    " const i = find(menu); return i ? i.mapToItem(null, %d, i.height / 2) : null; })()" % (title, dx))
        return QPointF(p.x(), p.y()).toPoint()

    def click(self, pos, button=Qt.MouseButton.LeftButton):
        QTest.mouseClick(self.window, button, Qt.KeyboardModifier.NoModifier, pos)
        QTest.qWait(10)

    def sub(self, depth=1):
        """Fenster des n-ten Untermenüs oder None."""
        path = "menu.childDialog" + "?.mainItem.childDialog" * (depth - 1)
        return self.js(path)

    def sub_js(self, code, depth=1):
        return self.js("(d => %s)(menu.childDialog%s)" % (code, "?.mainItem.childDialog" * (depth - 1)))


def test_content(d):
    same(d.titles("pinned"), ["Internet", "E-Mail"], "oben links Internet und E-Mail")
    same(d.js("kickerModel.pinned.map(e => e.subtitle).join()"), "Firefox,Thunderbird", "mit Programmnamen in der zweiten Zeile")
    same(d.titles("frequent"), ["Dolphin", "Kate", "Konsole", "Discover", "Gwenview", "Okular"],
         "sechs Programme: oft benutzte zuerst, dann aufgefüllt, Firefox nicht doppelt")
    same(d.titles("places"), ["Eigene Dateien", "Zuletzt verwendete Dokumente", "Eigene Bilder", "Eigene Musik", "Arbeitsplatz", None,
                              "Systemsteuerung", "Drucker und Faxgeräte", None, "Hilfe und Support", "Suchen", "Ausführen..."],
         "rechte Spalte wie im deutschen XP")
    same(d.titles("session"), ["Abmelden", "Computer ausschalten"], "Fuß: Abmelden und Computer ausschalten")
    d.open()
    ok(d.js("menu.width") >= 380, "mindestens 380 px breit wie XP")
    same(round(d.js("menu.height")), 480, "480 px hoch bei 2 + 6 Zeilen (gemessen: 478)")
    d.open(False)


def test_open_close(d):
    ok(not d.is_open(), "Menü ist anfangs zu")
    d.plasmoid.activated.emit()
    QTest.qWait(150)
    ok(d.is_open() and d.window.isActive(), "Meta-Taste öffnet das Menü und gibt ihm den Fokus")
    same(d.plasmoid.status, 4, "Leiste bleibt sichtbar (RequiresAttentionStatus)")
    d.plasmoid.activated.emit()
    QTest.qWait(30)
    ok(not d.is_open(), "Meta-Taste schließt es wieder")
    same(d.plasmoid.status, 2, "Status danach wieder ActiveStatus")
    middle = QPoint(40, 15)
    QTest.mouseClick(d.panel, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, middle)
    QTest.qWait(30)
    ok(d.is_open(), "Klick auf „start“ öffnet")
    # beim Drücken verliert das Menü den Fokus und geht zu; das Loslassen darf es nicht neu öffnen
    QTest.mousePress(d.panel, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, middle)
    d.other.requestActivate()
    QTest.qWait(200)
    QTest.mouseRelease(d.panel, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, middle)
    QTest.qWait(30)
    ok(not d.is_open(), "Klick auf „start“ bei offenem Menü schließt es und öffnet es nicht erneut")
    d.open()
    d.other.requestActivate()
    QTest.qWait(200)
    ok(not d.is_open(), "Klick in ein anderes Fenster schließt")
    d.open()
    d.key(K.Key_Escape)
    ok(not d.is_open(), "Escape schließt")


def test_keyboard(d):
    d.open()
    same(d.current(), "", "nach dem Öffnen ist nichts ausgewählt")
    d.key(K.Key_Down)
    same(d.current(), "Internet", "Runter: erste Zeile")
    seen = [d.current()]
    for _ in range(9):
        d.key(K.Key_Down)
        seen.append(d.current())
    same(seen, ["Internet", "E-Mail", "Dolphin", "Kate", "Konsole", "Discover", "Gwenview", "Okular", "Alle Programme", "Abmelden"],
         "Runter durch die linke Spalte bis in den Fuß")
    d.key(K.Key_Right)
    same(d.current(), "Computer ausschalten", "Rechts im Fuß")
    d.key(K.Key_Up)
    same(d.current(), "Ausführen...", "Hoch aus dem Fuß: unterste Zeile rechts")
    d.key(K.Key_Up, K.Key_Up, K.Key_Up)
    same(d.current(), "Drucker und Faxgeräte", "Trennlinien werden übersprungen")
    d.key(K.Key_Left)
    ok(d.current() in ("Discover", "Konsole"), f"Links: Zeile auf gleicher Höhe ({d.current()})")
    d.open(False)
    d.open()
    d.key(K.Key_Tab, K.Key_Tab)
    same(d.current(), "Eigene Dateien", "Tab wechselt die Spalte")
    d.key(K.Key_Return)
    ok(not d.is_open(), "Eingabe startet und schließt")
    ok(len(mocks.LOG) == 1 and mocks.LOG[0][0] == "URL" and mocks.LOG[0][1].startswith("file:///"), f"Eigene Dateien öffnet den Ordner ({mocks.LOG})")
    d.open()
    d.key(K.Key_Down, K.Key_Return)
    same(mocks.LOG, [("Computer", "Firefox", "", None)], "Internet startet den Standard-Browser")
    d.open()
    d.key(K.Key_Up)
    same(d.current(), "Alle Programme", "Hoch beginnt bei „Alle Programme“")


def test_submenus(d):
    d.open()
    d.key(K.Key_Up, K.Key_Right)
    QTest.qWait(50)
    ok(d.sub() is not None and d.sub_js("d.visible && d.mainItem.count") == 6, "Rechts öffnet „Alle Programme“")
    same(d.sub_js("d.mainItem.currentIndex"), 0, "erste Zeile ausgewählt")
    sub = d.sub()
    sub.requestActivate()
    QTest.qWait(200)
    ok(d.is_open(), "Fokus im Untermenü schließt das Hauptmenü nicht")
    d.key(K.Key_Right, window=sub)
    QTest.qWait(150)
    same(d.sub_js("d?.mainItem.count", 2), 3, "Büroprogramme als zweites Untermenü")
    sub2 = d.sub(2)
    sub2.requestActivate()
    QTest.qWait(150)
    d.key(K.Key_Down, window=sub2)
    same(d.sub_js("d.mainItem.currentIndex", 2), 1, "Runter im zweiten Untermenü")
    d.key(K.Key_Left, window=sub2)
    QTest.qWait(200)
    ok(d.sub(2) is None and d.sub() is not None and d.is_open(), "Links schließt nur das zweite Untermenü")
    ok(d.sub().isActive(), "das erste Untermenü bekommt den Fokus zurück")
    d.key(K.Key_Left, window=d.sub())
    QTest.qWait(250)
    ok(d.sub() is None and d.is_open() and d.window.isActive(), "Links schließt das erste, das Hauptmenü bekommt den Fokus zurück")
    same(d.current(), "Alle Programme", "die Auswahl bleibt")
    d.key(K.Key_Right)
    sub = d.sub()
    sub.requestActivate()
    d.key(K.Key_Right, window=sub)
    QTest.qWait(150)
    sub2 = d.sub(2)
    sub2.requestActivate()
    d.key(K.Key_Return, window=sub2)
    QTest.qWait(50)
    ok([e[1] for e in mocks.LOG] == ["Okular"], f"Eingabe startet das Programm im Untermenü ({mocks.LOG})")
    ok(not d.is_open() and d.sub() is None, "danach ist alles zu")

    # Maus: Verweilen öffnet, eine andere Zeile schließt
    d.open()
    for title, count in (("Alle Programme", 6), ("Zuletzt verwendete Dokumente", 2)):
        pos = d.point(title) if title != "Alle Programme" else QPoint(60, round(d.js("menu.height")) - 41 - 18)
        QTest.mouseMove(d.window, pos)
        QTest.mouseMove(d.window, pos + QPoint(2, 0))
        same(d.current(), title, f"Maus wählt „{title}“")
        ok(d.sub() is None or title != "Alle Programme", "Untermenü wartet kurz")
        QTest.qWait(400)
        same(d.sub_js("d?.mainItem.count"), count, f"Verweilen öffnet „{title}“")
    pos = d.point("Systemsteuerung")
    QTest.mouseMove(d.window, pos)
    QTest.mouseMove(d.window, pos + QPoint(2, 0))
    ok(d.sub() is not None, "Untermenü bleibt beim Darüberfahren kurz offen")
    QTest.qWait(400)
    ok(d.sub() is None, "und schließt nach dem Verweilen auf einer anderen Zeile")
    # Tippen im Untermenü landet in der Suche
    d.key(K.Key_Escape)
    d.open()
    d.key(K.Key_Up, K.Key_Right)
    sub = d.sub()
    sub.requestActivate()
    QTest.qWait(50)
    d.key("k", window=sub)
    QTest.qWait(250)
    ok(d.js("menu.searching") and d.sub() is None and d.is_open(), "Tippen im Untermenü startet die Suche")
    d.open(False)


def test_mouse(d):
    want = {"Internet": ("Computer", "Firefox"), "E-Mail": ("Computer", "Thunderbird"), "Dolphin": ("Oft benutzt", "Dolphin"),
            "Discover": ("Computer", "Discover"), "Arbeitsplatz": ("URL", "file:///"), "Systemsteuerung": ("Computer", "Systemeinstellungen"),
            "Drucker und Faxgeräte": ("Computer", "Drucker"), "Hilfe und Support": ("Computer", "Hilfezentrum"),
            "Suchen": ("Computer", "KFind"), "Ausführen...": ("Computer", "KRunner anzeigen"),
            "Abmelden": ("Sitzung", "Abmelden"), "Computer ausschalten": ("Sitzung", "Herunterfahren")}
    for title, entry in want.items():
        d.open()
        d.click(d.point(title))
        same([e[:2] for e in mocks.LOG], [entry], f"Klick auf „{title}“")
        ok(not d.is_open(), f"„{title}“ schließt das Menü")
    d.open()
    d.click(QPoint(33, 32))
    same(mocks.LOG, [("Systemeinstellungen", "kcm_users", "", None)], "Klick auf das Benutzerbild")


def test_context_menu(d):
    d.open()
    d.click(d.point("Kate"), Qt.MouseButton.RightButton)
    ok(d.js("ActionMenu.opened"), "Rechtsklick auf ein Programm öffnet das Kontextmenü")
    d.other.requestActivate()       # das Kontextmenü hat im echten Plasma den Fokus
    QTest.qWait(200)
    ok(d.is_open(), "solange es offen ist, bleibt das Startmenü offen")
    d.window.requestActivate()
    texts = d.js("ActionMenu.actionList.map(a => a.text ?? a.type).join('|')")
    same(texts, "Neues Fenster|separator|Add to Favorites", "Einträge: Aktionen des Programms und Anheften")
    d.js("(() => { const a = ActionMenu.actionList[2]; ActionMenu.triggerAction(a.actionId, a.actionArgument); ActionMenu.__menu.close(); })()")
    QTest.qWait(50)
    same(d.titles("pinned"), ["Internet", "E-Mail", "Kate"], "angeheftet: erscheint oben")
    ok("Kate" not in d.titles("frequent") and len(d.titles("frequent")) == 6, "und nicht mehr unten")
    d.js("kickerModel.rootModel.favoritesModel.removeFavorite('applications:org.kde.kate.desktop')")
    QTest.qWait(50)
    d.open(False)

    d.open()
    d.click(d.point("Kate"), Qt.MouseButton.RightButton)
    d.js("(() => { const a = ActionMenu.actionList[0]; ActionMenu.triggerAction(a.actionId, a.actionArgument); ActionMenu.__menu.close(); })()")
    same([e[:4] for e in mocks.LOG], [("Oft benutzt", "Kate", "_kicker_jumpListAction", 1)], "Aktion geht an das richtige Programm")
    QTest.qWait(30)
    ok(not d.is_open(), "und schließt das Menü")

    d.open()
    d.click(d.point("Computer ausschalten"), Qt.MouseButton.RightButton)
    same(d.js("ActionMenu.actionList.map(a => a.text).join('|')"), "Neu starten|Standby", "Rechtsklick auf Computer ausschalten")
    d.js("(() => { const a = ActionMenu.actionList[0]; ActionMenu.triggerAction(a.actionId, a.actionArgument); ActionMenu.__menu.close(); })()")
    same([e[:3] for e in mocks.LOG], [("Sitzung", "Neu starten", "")], "Neu starten löst genau diesen Befehl aus")
    d.open(False)
    d.open()
    d.click(d.point("Eigene Dateien"), Qt.MouseButton.RightButton)
    ok(not d.js("ActionMenu.opened"), "kein Kontextmenü bei Ordnern")
    d.open(False)


def test_search(d):
    d.open()
    d.key("kon")
    ok(d.js("menu.searching"), "Tippen startet die Suche")
    same(d.js("kickerModel.runnerModel.query"), "kon", "Suchtext kommt an")
    d.key(K.Key_Return)
    same(mocks.LOG, [("Treffer", "Konsole", "", None)], "Eingabe startet den ersten Treffer")
    ok(not d.is_open(), "und schließt")
    d.open()
    ok(not d.js("menu.searching"), "beim nächsten Öffnen ist die Suche leer")
    d.key("k", K.Key_Down, K.Key_Down, K.Key_Up, K.Key_Return)
    ok(len(mocks.LOG) == 1 and mocks.LOG[0][1] == [a["display"] for a in mocks.APPS if "k" in a["display"].lower()][1],
       f"Pfeiltasten wählen den Treffer ({mocks.LOG})")
    d.open()
    d.key("xyz")
    d.key(K.Key_Return)
    QTest.qWait(50)
    ok(d.is_open() and mocks.LOG == [], "ohne Treffer passiert nichts")
    d.key(K.Key_Escape)
    ok(d.is_open() and not d.js("menu.searching"), "Escape leert zuerst die Suche")
    d.key(K.Key_Escape)
    ok(not d.is_open(), "das zweite Escape schließt")


def test_configuration(d):
    config = mocks.SHARED["config"]
    config.insert("showEmail", False)
    config.insert("frequentCount", 3)
    d.js("kickerModel.scheduleRefresh()")
    QTest.qWait(30)
    same(d.titles("pinned"), ["Internet"], "E-Mail abschaltbar")
    same(len(d.titles("frequent")), 3, "Anzahl der Programme einstellbar")
    config.insert("showEmail", True)
    config.insert("frequentCount", 15)
    d.js("kickerModel.scheduleRefresh()")
    QTest.qWait(30)
    d.js("menu.maximumHeight = 420")
    rows = d.js("menu.frequentShown.length")
    ok(0 < rows < len(d.titles("frequent")) and d.js("menu.height") <= 480, f"kleiner Bildschirm: weniger Zeilen ({rows})")
    d.js("menu.maximumHeight = 10000")
    config.insert("frequentCount", 6)

    saved = dict(mocks.INSTALLED)
    for name in ("systemsettings.desktop", "kcm_printer_manager.desktop", "org.kde.khelpcenter.desktop", "org.kde.kfind.desktop",
                 "org.mozilla.Thunderbird.desktop"):
        del mocks.INSTALLED[name]
    mocks.INSTALLED["org.kde.kmail2.desktop"] = mocks.app("KMail", "org.kde.kmail2.desktop", "internet-mail")
    d.js("(() => { const m = kickerModel.data[0]; m.systemApplications = m.systemApplications; })()")
    QTest.qWait(30)
    same(d.titles("places")[5:], [None, "Suchen", "Ausführen..."], "fehlende Programme: Zeile und leere Gruppe entfallen, Suchen nimmt KRunner")
    same(d.js("kickerModel.pinned[1].subtitle"), "KMail", "nächstes installiertes Mailprogramm")
    mocks.INSTALLED.clear()
    mocks.INSTALLED.update(saved)


def test_look(d, variant="blue"):
    d.open()
    image = d.window.grabWindow()
    ratio = d.window.devicePixelRatio()

    def near(x, y, want, what, tolerance=6):
        c, w = image.pixelColor(round(x * ratio), round(y * ratio)), QColor(want)
        ok(max(abs(c.red() - w.red()), abs(c.green() - w.green()), abs(c.blue() - w.blue())) <= tolerance,
           f"{what}: {c.name()} statt {want}")

    sys.path.insert(0, str(ROOT / "tools"))
    from luna_tokens import load_variant
    t = load_variant(variant)
    w, h = d.js("menu.width"), d.js("menu.height")
    near(6, 74, t.color("startmenu.left.background"), "linke Spalte")
    near(w - 12, 74, t.color("startmenu.right.background"), "rechte Spalte")
    near(w - 30, 32, t.gradient_at("startmenu.header", 0.508), "Kopf")
    near(20, h - 20.5, t.gradient_at("startmenu.footer", 0.5), "Fuß")
    ok(image.pixelColor(0, 0).alpha() < 128, "obere Ecke ist rund (durchsichtig)")
    pos = d.point("Kate", 2)
    d.js("menu.current = null")
    QTest.mouseMove(d.window, d.point("Kate"))
    QTest.mouseMove(d.window, d.point("Kate") + QPoint(1, 0))
    image = d.window.grabWindow()
    near(pos.x() + 4, pos.y() - 18, t.color("selection.background"), "Auswahl")

    d.open(False)
    d.open()
    d.key(K.Key_Up, K.Key_Right)
    QTest.qWait(50)
    image = d.sub().grabWindow()
    w, h = d.sub().width(), d.sub().height()
    for x, y, side in ((0, 10, "links"), (w - 1, 10, "rechts"), (20, 0, "oben"), (20, h - 1, "unten")):
        near(x, y, t.color("menu.border"), f"Untermenü: Rand {side}")
    for x in (3, w - 4):
        near(x, 4, t.color("selection.background"), f"Untermenü: Markierung bis zum Rand (x={x})")
    near(w // 2, h - 3, t.color("menu.background"), "Untermenü: weiß")
    d.open(False)


def set_variant(engine, name):
    """So wie Plasma, wenn ein anderer Stil aktiv wird: xp-startbutton.svg bringt andere Marken mit."""
    svg = ET.parse(ROOT / f"src/plasma-style/luna-{name}/widgets/xp-startbutton.svg").getroot()
    ids = [e.get("id") for e in svg.iter() if (e.get("id") or "").startswith("hint-variant-")]
    component = QQmlComponent(engine)
    component.setData(b"import QtQml; import org.kde.ksvg; QtObject { function set(ids) { ElementStore.ids = ids } }", QUrl())
    setter = component.create()
    engine.globalObject().setProperty("xpSetter", engine.newQObject(setter))
    engine.evaluate(f"xpSetter.set({ids!r})")
    QTest.qWait(20)


def test_variants(d):
    for variant in ("olive", "silver", "blue"):     # Blau am Schluss: auch der Weg zurück
        set_variant(d.engine, variant)
        same(d.js("XpTheme.variant"), variant, "Startmenü folgt dem Plasma-Stil")
        test_look(d, variant)
    # Pfeile auf der Markierung sind nur weiß, wenn auch die Schrift dort weiß ist
    for name in ("XpMenuEntry.qml", "ItemListDelegate.qml"):
        ok('&& Qt.colorEqual(XpTheme.highlightText, "#FFFFFF") ? "../images/arrow-selected.svg"' in (PKG / "ui" / name).read_text(), f"{name}: Pfeilfarbe")


def make_engine(locale):
    QLocale.setDefault(QLocale(locale))
    engine = QQmlEngine()
    engine.warnings.connect(lambda items: warnings.extend(i.toString() for i in items))
    return engine


def preview(d, target, args):
    d.open()
    d.js("menu.maximumHeight = 10000")      # der Bildschirm ohne Anzeige ist nur 800 px hoch
    subs = []
    if "--search" in args:
        d.key("k")
    if "--programs" in args:
        d.key(K.Key_Up, K.Key_Right)
        QTest.qWait(50)
        d.key(K.Key_Right, window=d.sub())
        QTest.qWait(200)
        subs = [d.sub(), d.sub(2)]
    QTest.qWait(100)
    main_image = d.window.grabWindow()
    ratio = d.window.devicePixelRatio()
    main_image.setDevicePixelRatio(ratio)
    x, y, boxes = 0, 0, [(0, 0, main_image)]
    for n, sub in enumerate(subs, 1):
        # Position wie SubMenu::popupPosition(): rechts neben der Zeile, unten am Bildschirm entlang
        p = d.sub_js("d.visualParent.mapToItem(null, d.visualParent.width, 0)", n)
        x, y = x + p.x(), y + p.y()
        row = d.sub_js("d.visualParent.height", n)
        while y + sub.height() > d.window.height():
            y -= row
        image = sub.grabWindow()
        image.setDevicePixelRatio(ratio)
        boxes.append((x, y, image))
    width = max(bx + i.width() / ratio for bx, _, i in boxes)
    out = QImage(round(width * ratio), round(max(by + i.height() / ratio for _, by, i in boxes) * ratio), QImage.Format.Format_ARGB32)
    out.setDevicePixelRatio(ratio)
    out.fill(QColor("#7FA3D8") if subs else Qt.GlobalColor.transparent)
    painter = QPainter(out)
    for bx, by, i in boxes:
        painter.drawImage(QPointF(bx, by), i)
    painter.end()
    out.save(target)
    print(f"{target}: {out.width()}×{out.height()}")


def main():
    args = sys.argv[1:]
    app = QGuiApplication([])
    font = QFont("Tahoma")
    font.setPointSizeF(8)
    app.setFont(font)
    engine = make_engine("de_DE")
    plasmoid = mocks.install(engine, PKG / "config/main.xml", os.environ.get("XP_TEST_ICONS"))
    desk = Desk(engine, plasmoid)
    if "--variant" in args:
        set_variant(engine, args[args.index("--variant") + 1])
    if "--preview" in args:
        preview(desk, args[args.index("--preview") + 1], args)
        code = 0
    else:
        for test in (test_content, test_open_close, test_keyboard, test_submenus, test_mouse, test_context_menu, test_search,
                     test_look, test_variants, test_configuration):
            try:
                test(desk)
            except Exception as error:
                ok(False, f"{test.__name__}: {type(error).__name__}: {error}")
            desk.open(False)
        same(warnings, [], "keine QML-Warnungen im ganzen Ablauf")
        print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen")
        code = 1 if failed else 0
    desk.window.close()
    for item in (desk.root, desk.panel, desk.other, engine):
        shiboken6.delete(item)
    return code


if __name__ == "__main__":
    sys.exit(main())
