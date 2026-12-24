#!/usr/bin/env python3
"""Prüft das Anmelde-Theme luna-sddm und scripts/sddm-theme.sh (Phase 8).

Teil 1 und 2 brauchen nur Python und Bash; das Skript läuft in einem künstlichen Wurzelverzeichnis und fasst
/usr und /etc nicht an. Teil 3 bedient die echte Main.qml mit Attrappen für SDDM (PySide6, sonst übersprungen;
QT_PYTHON=… wählt ein Python). Voraussetzung: ./tools/build.sh

Aufruf: python3 tests/test-sddm.py
        … --preview ORDNER   zeichnet anmeldung.png, fehler.png, ausschalten.png (XP_TEST_FONTS)
"""
import configparser
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build/sddm/luna-sddm"
SCRIPT = ROOT / "scripts/sddm-theme.sh"
passed = failed = 0


def ok(cond, msg):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    if not cond:
        print(f"  FAIL  {msg}")


def same(got, want, msg):
    ok(got == want, f"{msg}\n        erwartet: {want}\n        erhalten: {got}")


def package():
    print("1) Paket")
    r = subprocess.run([sys.executable, ROOT / "tools/make-sddm.py", "--check"], capture_output=True, text=True)
    ok(r.returncode == 0, "aktuell gegenüber den Tokens: " + r.stdout)
    meta = configparser.ConfigParser(interpolation=None)
    meta.optionxform = str
    meta.read(BUILD / "metadata.desktop", encoding="utf-8")
    meta = meta["SddmGreeterTheme"]
    same(meta["QtVersion"], "6", "läuft mit dem Qt-6-Greeter")
    for key in ("MainScript", "ConfigFile", "Screenshot"):
        ok((BUILD / meta[key]).is_file(), f"{key} vorhanden")
    ok("@" not in "".join(meta.values()), "keine E-Mail-Adresse")
    qml = (BUILD / "Main.qml").read_text(encoding="utf-8")
    same(sorted(set(re.findall(r"^import (\S+)", qml, re.M))), ["QtQuick", "QtQuick.Shapes"], "nur QtQuick-Module")
    icons = set(re.findall(r'"images/([\w-]+\.png)"', qml)) | {f"{n}.png" for n in re.findall(r'icon: "(\w+)"', qml)}
    same(sorted(p.name for p in (BUILD / "images").iterdir()), sorted(icons), "genau die benutzten Bilder liegen bei")
    ok((BUILD / "faces/.face.icon").stat().st_size > 0, "Standardbild für Benutzer")
    ok("@color" not in qml and "@stops" not in qml, "alle Platzhalter ersetzt")
    ok(not re.search(r"console\.|XMLHttpRequest|https?://", qml), "protokolliert nichts und spricht mit niemandem (Kennwort)")


def script():
    print("2) scripts/sddm-theme.sh im künstlichen Wurzelverzeichnis")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        theme, confdir = root / "usr/share/sddm/themes/luna-sddm", root / "etc/sddm.conf.d"
        conf = confdir / "zz-plasma-xp-overlay.conf"

        def run(*args, code=0, msg=""):
            r = subprocess.run([SCRIPT, *args], env={**os.environ, "XPO_ROOT": tmp}, capture_output=True, text=True)
            same(r.returncode, code, f"{msg or ' '.join(args) or 'Probelauf'}: Rückgabewert ({r.stderr.strip()})")
            return r.stdout + r.stderr

        def tree():
            return {str(p.relative_to(root)): p.read_bytes() if p.is_file() else None for p in root.rglob("*")}

        run("--apply", code=1, msg="ohne SDDM")
        same(tree(), {}, "ohne SDDM: nichts angelegt")
        (root / "usr/share/sddm/themes/breeze").mkdir(parents=True)
        (root / "usr/bin").mkdir()
        run("--apply", code=1, msg="ohne Qt-6-Greeter")
        greeter = root / "usr/bin/sddm-greeter-qt6"
        greeter.write_text('#!/bin/sh\necho "GREETER $@"\n')
        greeter.chmod(0o755)
        (root / "usr/lib/sddm/sddm.conf.d").mkdir(parents=True)
        (root / "usr/lib/sddm/sddm.conf.d/default.conf").write_text("[Theme]\nCurrent=maldives\n")
        confdir.mkdir(parents=True)
        (confdir / "kde_settings.conf").write_text("[Theme]\nCurrent=breeze\n[Users]\nMaximumUid=60000\n")
        (root / "etc/sddm.conf").write_text("[Theme]\n#Current=x\n[Autologin]\nCurrent=y\n")
        before = tree()

        out = run()
        ok("breeze – aus: /etc/sddm.conf.d/kde_settings.conf" in out, "Probelauf nennt das jetzige Theme")
        same(tree(), before, "Probelauf ändert nichts")
        ok(f"--test-mode --theme {BUILD}" in run("--preview"), "Vorschau startet den Greeter im Testmodus")
        same(tree(), before, "Vorschau ändert nichts")

        out = run("--apply")
        ok("luna-sddm – aus: /etc/sddm.conf.d/zz-plasma-xp-overlay.conf" in out, "Theme ist danach das wirksame")
        after = tree()
        same({k: after.get(k) for k in before}, before, "vorhandene Dateien unverändert")
        want = {str(p.relative_to(BUILD)) for p in BUILD.rglob("*") if p.is_file()}
        same({str(p.relative_to(theme)) for p in theme.rglob("*") if p.is_file()} - {".plasma-xp-overlay"}, want, "alle Dateien kopiert")
        ok(all(p.stat().st_mode & 0o777 == (0o755 if p.is_dir() else 0o644) for p in theme.rglob("*")), "für den Benutzer sddm lesbar, nur für root schreibbar")
        same({k for k in after if k not in before and not k.startswith("usr/share/sddm/themes/luna-sddm")},
             {"etc/sddm.conf.d/zz-plasma-xp-overlay.conf"}, "sonst nur eine neue Datei")
        run("--apply", msg="zweites --apply")
        same(tree(), after, "zweites --apply ändert nichts")

        (theme / "theme.conf.user").write_text("eigene")
        out = run("--remove")
        ok("fremde Dateien" in out and "breeze" in out, "--remove meldet fremde Datei und das vorige Theme")
        same([p.name for p in theme.rglob("*")], ["theme.conf.user"], "nur die fremde Datei bleibt")
        out = run("--apply", code=1, msg="Ordner mit fremdem Inhalt")
        (theme / "theme.conf.user").unlink()
        theme.rmdir()
        same(tree(), before, "danach alles wie vorher")
        run("--remove", msg="--remove ohne Installation")
        same(tree(), before, "--remove ohne Installation ändert nichts")

        for path, text in ((root / "etc/sddm.conf", "[Theme]\nCurrent = maya # x\n"), (confdir / "zzz.conf", "[Theme]\nCurrent=maya\n")):
            old = path.read_text() if path.exists() else None
            path.write_text(text)
            state = tree()
            out = run("--apply", code=1, msg=f"{path.name} hat Vorrang")
            ok(path.name in out, f"{path.name} wird genannt")
            same(tree(), state, f"{path.name}: nichts geändert")
            path.unlink() if old is None else path.write_text(old)
        conf.write_text("[Theme]\nCurrent=fremd\n")
        run("--apply", code=1, msg="fremde Einstellungsdatei")
        run("--remove", code=1, msg="fremde Einstellungsdatei bei --remove")
        same(conf.read_text(), "[Theme]\nCurrent=fremd\n", "fremde Einstellungsdatei bleibt")
        conf.unlink()
        theme.symlink_to(root / "usr/share/sddm/themes/breeze")
        run("--apply", code=1, msg="Ziel ist ein Verweis")
        theme.unlink()
        same(tree(), before, "Fehlerfälle hinterlassen nichts")
        run("--quatsch", code=1)
    if os.geteuid() != 0:
        r = subprocess.run([SCRIPT, "--remove"], env={k: v for k, v in os.environ.items() if k != "XPO_ROOT"}, capture_output=True, text=True)
        ok(r.returncode == 1 and "sudo" in r.stderr, "ohne root: Hinweis auf sudo")


def qt_run(preview=None):
    from PySide6.QtCore import Property, QAbstractListModel, QByteArray, QLocale, QObject, QPoint, Qt, QUrl, Signal, Slot
    from PySide6.QtGui import QFontDatabase, QGuiApplication
    from PySide6.QtQuick import QQuickItem, QQuickView
    from PySide6.QtTest import QTest

    class Model(QAbstractListModel):
        def __init__(self, roles, rows, last=0):
            super().__init__()
            self.roles, self.rows, self.last = roles, rows, last

        def roleNames(self):
            return {Qt.UserRole + i: QByteArray(r.encode()) for i, r in enumerate(self.roles)}

        def rowCount(self, parent=None):
            return len(self.rows)

        def data(self, index, role=0):
            return self.rows[index.row()][role - Qt.UserRole]

        lastIndex = Property(int, lambda s: s.last, constant=True)
        count = Property(int, lambda s: len(s.rows), constant=True)

    class Sddm(QObject):
        loginSucceeded, loginFailed, informationMessage, changed = Signal(), Signal(), Signal(str), Signal()

        def __init__(self, can=True):
            super().__init__()
            self.can, self.calls = can, []

        canPowerOff = Property(bool, lambda s: s.can, notify=changed)
        canReboot = Property(bool, lambda s: s.can, notify=changed)
        canSuspend = Property(bool, lambda s: s.can, notify=changed)

        @Slot(str, str, int)
        def login(self, user, password, session):
            self.calls.append((user, password, session))

        @Slot()
        def powerOff(self):
            self.calls.append("powerOff")

        @Slot()
        def reboot(self):
            self.calls.append("reboot")

        @Slot()
        def suspend(self):
            self.calls.append("suspend")

    class Layout(QObject):
        def __init__(self, name):
            super().__init__()
            self.name = name
        shortName = longName = Property(str, lambda s: s.name, constant=True)

    class Keyboard(QObject):
        changed = Signal()

        def __init__(self, names):
            super().__init__()
            self.items, self.index, self.caps = [Layout(n) for n in names], 0, False

        def set_index(self, i):
            self.index = i
            self.changed.emit()

        layouts = Property("QVariantList", lambda s: s.items, notify=changed)
        currentLayout = Property(int, lambda s: s.index, set_index, notify=changed)
        capsLock = Property(bool, lambda s: s.caps, notify=changed)
        enabled = Property(bool, lambda s: True, constant=True)

    app = QGuiApplication.instance() or QGuiApplication(["test"])
    QLocale.setDefault(QLocale("de_DE"))
    for f in Path(os.environ.get("XP_TEST_FONTS", "/nonexistent")).glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))
    problems, keep = [], []
    roles = ["name", "realName", "homeDir", "icon", "needsPassword"]
    face = QUrl.fromLocalFile(str(BUILD / "faces/.face.icon")).toString()
    names = [("anna", "Anna Beispiel"), ("ben", ""), ("xptest", "XP Test")]

    class Screen:
        def __init__(self, users=names, size=(1024, 768), last=0, can=True, layouts=("Deutsch",), icon=face, sessions=2):
            self.sddm, self.keyboard = Sddm(can), Keyboard(layouts)
            self.users = Model(roles, [(n, r, "/home/" + n, icon, True) for n, r in users], last)
            self.sessions = Model(["name"], [("Plasma (Wayland)",), ("Plasma (X11)",)][:sessions], 0)
            self.view = QQuickView()
            self.view.engine().warnings.connect(lambda ws: problems.extend(w.toString() for w in ws))
            ctx = self.view.rootContext()
            for k, v in (("sddm", self.sddm), ("userModel", self.users), ("sessionModel", self.sessions), ("keyboard", self.keyboard)):
                ctx.setContextProperty(k, v)
            self.view.setResizeMode(QQuickView.SizeRootObjectToView)
            self.view.resize(*size)
            self.view.setSource(QUrl.fromLocalFile(str(BUILD / "Main.qml")))
            problems.extend(e.toString() for e in self.view.errors())
            self.view.show()
            self.view.requestActivate()
            self.root = self.view.rootObject()
            keep.append(self)
            self.wait()

        def wait(self, ms=60):
            QTest.qWait(ms)

        def find(self, name):
            def walk(item):
                if item.objectName() == name:
                    return item
                return next((r for c in item.childItems() if (r := walk(c))), None)
            return walk(self.root)

        def box(self, name):
            item = self.find(name)
            return item.mapRectToScene(item.boundingRect())

        def click(self, name):
            p = self.box(name).center()
            QTest.mouseClick(self.view, Qt.LeftButton, Qt.NoModifier, QPoint(int(p.x()), int(p.y())))
            self.wait()

        def key(self, *keys):
            for k in keys:
                QTest.keyClick(self.view, k)
            self.wait(20)

        def type(self, text):
            for ch in text:
                QTest.sendKeyEvent(QTest.Click, self.view, Qt.Key_unknown, ch, Qt.NoModifier)
            self.wait(20)

        def prop(self, name):
            return self.root.property(name)

        def grab(self, path):
            self.wait(250)
            self.view.grabWindow().save(str(path))

    if preview:
        out = Path(preview)
        out.mkdir(parents=True, exist_ok=True)
        s = Screen(size=(1600, 900))
        s.grab(out / "anmeldung.png")
        s.type("geheim")
        s.key(Qt.Key_Return)
        s.sddm.loginFailed.emit()
        s.grab(out / "fehler.png")
        s.click("power")
        s.grab(out / "ausschalten.png")
        print("\n".join(problems))
        return

    print("3) Anmeldebildschirm bedienen")
    s = Screen(last=1)
    same(s.prop("userIndex"), 1, "zuletzt angemeldeter Benutzer ist gewählt")
    s.type("geheim")
    same(s.find("password1").property("text"), "geheim", "Kennwortfeld ist sofort bereit")
    s.key(Qt.Key_Return)
    same(s.sddm.calls, [("ben", "geheim", 0)], "Eingabetaste meldet an")
    s.key(Qt.Key_Return)
    s.click("go1")
    same(len(s.sddm.calls), 1, "keine zweite Anmeldung, solange die erste läuft")
    s.sddm.loginFailed.emit()
    s.wait()
    same(s.find("password1").property("text"), "", "nach einem Fehler ist das Feld leer")
    ok(s.prop("hintText") != "", "  … und es steht ein Hinweis da")
    s.type("zwei")
    s.click("go1")
    same(s.sddm.calls[-1], ("ben", "zwei", 0), "nach dem Fehler klappt der nächste Versuch, auch mit dem grünen Pfeil")
    s.sddm.informationMessage.emit("Finger auflegen")
    s.wait()
    same(s.prop("hintText"), "Finger auflegen", "Meldungen von PAM werden gezeigt")
    s.sddm.loginFailed.emit()
    s.wait()

    s.type("halb")
    s.key(Qt.Key_Down)
    same(s.prop("userIndex"), 2, "Pfeil nach unten")
    same(s.find("password1").property("text"), "", "angefangenes Kennwort wird beim Wechsel gelöscht")
    s.key(Qt.Key_Down)
    same(s.prop("userIndex"), 2, "  … bleibt am Ende stehen")
    s.key(Qt.Key_Up, Qt.Key_Up, Qt.Key_Up)
    same(s.prop("userIndex"), 0, "Pfeil nach oben bis zum Anfang")
    s.type("mit ö & \" 'x'")
    s.key(Qt.Key_Enter)
    same(s.sddm.calls[-1], ("anna", "mit ö & \" 'x'", 0), "Sonderzeichen kommen unverändert an")
    s.sddm.loginFailed.emit()
    r = s.box("users")
    QTest.mouseClick(s.view, Qt.LeftButton, Qt.NoModifier, QPoint(int(r.x() + 40), int(r.bottom() - 40)))
    s.wait()
    same(s.prop("userIndex"), 2, "Mausklick wählt den Benutzer")
    s.key(Qt.Key_Return)
    same(s.sddm.calls[-1], ("xptest", "", 0), "leeres Kennwort ist erlaubt (Konten ohne Kennwort)")
    s.sddm.loginFailed.emit()
    s.wait()

    same(s.prop("sessionName"), "Plasma (Wayland)", "Name der Sitzung")
    s.click("session")
    ok(s.prop("sessionOpen"), "Sitzungsliste öffnet")
    r = s.box("sessionMenu")
    QTest.mouseClick(s.view, Qt.LeftButton, Qt.NoModifier, QPoint(int(r.center().x()), int(r.bottom() - 8)))
    s.wait()
    same((s.prop("sessionIndex"), s.prop("sessionName"), s.prop("sessionOpen")), (1, "Plasma (X11)", False), "Sitzung gewählt")
    s.type("x")
    s.key(Qt.Key_Return)
    same(s.sddm.calls[-1], ("xptest", "x", 1), "  … und beim Anmelden benutzt")
    s.sddm.loginFailed.emit()
    s.wait()

    for name in ("suspend", "powerOff", "reboot"):
        s.click("power")
        ok(s.prop("powerOpen"), "Ausschalten fragt nach")
        ok(name not in s.sddm.calls, f"{name}: nicht schon beim Öffnen")
        s.click(name)
        same((s.sddm.calls[-1], s.prop("powerOpen")), (name, False), name)
    n = len(s.sddm.calls)
    for close in (lambda: s.click("cancelPower"), lambda: s.key(Qt.Key_Escape), lambda: s.key(Qt.Key_Return)):
        s.click("power")
        close()
        ok(not s.prop("powerOpen"), "Abbrechen, Esc und Eingabe (Vorgabe: Abbrechen) schließen den Dialog")
    same(len(s.sddm.calls), n, "  … ohne etwas auszulösen")
    s.type("wieder")
    same(s.find("password2").property("text"), "wieder", "danach ist das Kennwortfeld wieder bereit")

    s.click("other")
    s.type("carla")
    s.key(Qt.Key_Return)
    s.type("pw")
    s.key(Qt.Key_Return)
    same(s.sddm.calls[-1], ("carla", "pw", 1), "anderer Benutzer")
    s.sddm.loginFailed.emit()
    s.wait()
    same((s.find("otherName").property("text"), s.find("otherPassword").property("text")), ("carla", ""), "Fehler: Name bleibt, Kennwort weg")
    s.click("other")
    ok(not s.prop("otherUser") and s.find("users").isVisible(), "zurück zur Liste")
    s.keyboard.caps = True
    s.keyboard.changed.emit()
    s.wait()
    ok("Feststelltaste" in s.prop("hintText"), "Hinweis auf die Feststelltaste")
    ok(not s.find("layout").isVisible(), "eine Tastaturbelegung: kein Umschalter")

    s = Screen(users=[], can=False, layouts=("Deutsch", "English"), sessions=0)
    s.type("root")
    s.key(Qt.Key_Tab)
    s.type("pw")
    s.key(Qt.Key_Down, Qt.Key_Return)
    same(s.sddm.calls, [("root", "pw", 0)], "ohne Benutzerliste: Name und Kennwort eintippen")
    s.click("power")
    s.click("powerOff")
    same(len(s.sddm.calls), 1, "Ausschalten nicht erlaubt: nichts passiert")
    s.key(Qt.Key_Escape)
    s.click("layout")
    same(s.keyboard.index, 1, "Tastaturbelegung umschalten")
    s.click("layout")
    same(s.keyboard.index, 0, "  … und zurück")

    many = [(f"user{i:02}", f"Sehr langer Name mit vielen Wörtern Nummer {i}") for i in range(20)]
    for size in ((800, 600), (1366, 768), (1600, 900), (1920, 1080), (3840, 2160), (1080, 1920)):
        for users, last in ((names, 0), (many, 19)):
            s = Screen(users=users, size=size, last=last, icon="file:///gibt/es/nicht")
            s.sddm.loginFailed.emit()
            s.wait()
            r, w = s.box(f"password{last}"), s.box("users")
            ok(r.left() >= w.left() and r.right() <= size[0] and r.top() >= w.top() - 1 and r.bottom() <= w.bottom() + 1,
               f"{size}, {len(users)} Benutzer: Kennwortfeld sichtbar {r} in {w}")
            ok(s.box("power").right() < s.box("session").left(), f"{size}: unten überlappt nichts")
            s.type("ok")
            s.key(Qt.Key_Return)
            same(s.sddm.calls, [(users[last][0], "ok", 0)], f"{size}, {len(users)} Benutzer: Anmelden geht")
            s.view.close()
    missing = [p for p in problems if "gibt/es/nicht" in p]
    ok(missing, "fehlendes Benutzerbild wurde versucht")
    same([p for p in problems if p not in missing], [], "keine QML-Fehler oder -Warnungen")
    ok(isinstance(s.root, QQuickItem) and app is not None, "Wurzel ist ein Item")


if __name__ == "__main__":
    if "--qt" in sys.argv:
        qt_run()
        print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen", flush=True)
        os._exit(failed > 0)        # ohne Abbau der Attrappen: der meldet nur „of null“
    elif "--preview" in sys.argv:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        qt_run(sys.argv[sys.argv.index("--preview") + 1])
        sys.stdout.flush()
        os._exit(0)
    else:
        if not BUILD.is_dir():
            sys.exit("Erst bauen: ./tools/build.sh")
        package()
        script()
        python = os.environ.get("QT_PYTHON", sys.executable)
        if subprocess.run([python, "-c", "import PySide6.QtQuick, PySide6.QtTest"], capture_output=True).returncode:
            print("3) übersprungen: PySide6 fehlt (QT_PYTHON=… setzen)")
        else:
            sys.stdout.flush()
            env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "LC_ALL": "C.UTF-8"}
            r = subprocess.run([python, __file__, "--qt"], env=env, timeout=100)
            ok(r.returncode == 0, "Teil 3 (Meldungen siehe oben)")
    print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen")
    sys.exit(failed > 0)
