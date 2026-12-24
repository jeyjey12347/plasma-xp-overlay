#!/usr/bin/env python3
"""Prüft das Icon-Theme src/icons/luna-icons.

Aufruf:  python3 tests/test-icons.py

Ohne weitere Pakete: Dateien aktuell, index.theme, Aliase, benötigte Namen, keine ungewollte
Übernahme fremder Namen, nur sichere SVG-Mittel.
Zusätzlich, wenn PySide6 da ist (QT_PYTHON=…): Qt findet und zeichnet jedes Symbol, auch so
umgeschrieben, wie KDE es für Farbschemas tut.
Zusätzlich, wenn PyGObject mit GTK 4 da ist (GI_PYTHON=…): GTK findet und lädt die Symbole.
Zusätzlich, wenn gtk-update-icon-cache da ist: das Theme ergibt einen gültigen Cache (in einer Kopie).
"""
import configparser
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME = ROOT / "src/icons/luna-icons"
MENU = ROOT / "src/plasmoids/org.xpoverlay.startmenu/contents/ui/KickerModel.qml"
passed = failed = 0

# Plan 6.11: Stufen 1–6
PLAN = """folder folder-open drive-harddisk drive-removable-media drive-optical user-trash user-trash-full
folder-documents folder-pictures folder-music systemsettings system-search system-run system-shutdown system-log-out
text-x-generic image-x-generic audio-x-generic video-x-generic package-x-generic
network-wired-activated network-wireless-100 audio-volume-high battery-100""".split()
# Dolphin-Seitenleiste und Arbeitsfläche (dolphin 26.08, kio 6.33)
SIDEBAR = """user-home user-desktop folder-documents folder-download folder-downloads folder-music folder-pictures
folder-videos folder-network folder-remote user-trash user-trash-full drive-harddisk drive-harddisk-root computer
document-open-recent inode-directory""".split()
# Namen, die Plasma im Infobereich fragt (plasma-pa, plasma-nm, powerdevil 6.8.4)
TRAY = ([f"audio-volume-{x}-symbolic" for x in ("muted", "low", "medium", "high")]
        + [f"battery-{p:03d}{c}-symbolic" for p in range(0, 101, 10) for c in ("", "-charging")]
        + [f"network-wireless-{p}{s}-symbolic" for p in range(0, 101, 20) for s in ("", "-locked", "-limited")]
        + [f"network-{x}-symbolic" for x in ("wired-activated", "wired-activated-locked", "wired-disconnected", "unavailable", "wireless-disconnected")])
# Hier muss Breeze antworten: eigene Bilder würden die Bedeutung verlieren
FOREIGN = """preferences-system-network preferences-system-bluetooth preferences-desktop-theme network-wireless-bluetooth
network-vpn network-mobile-100 network-flightmode-on battery-profile-powersave battery-missing application-pdf
application-json system-users system-software-update view-list-icons list-add configure dialog-ok-apply
edit-clear edit-select-all media-playback-start media-eject firefox thunderbird input-mouse""".split()


def check(ok, msg):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    if not ok:
        print(f"  FAIL  {msg}")


def lookup(names, name):
    """Kürzungsregel aus KIconLoaderPrivate::findMatchingIcon (kiconthemes 6.33), nur dieses Theme."""
    symbolic = name.endswith("-symbolic")
    media = {"text", "application", "image", "audio", "inode", "video", "message", "model", "multipart"}
    while name:
        if name in names:
            return name
        if name.endswith("-x-generic"):
            return None
        if symbolic:
            name = name[:-len("-symbolic")]
            if name in names:
                return name
        cut = name.rfind("-")
        if cut <= 1:
            generic = name + "-x-generic"
            return generic if name in media and generic in names else None
        name = name[:cut].removesuffix("-x") + ("-symbolic" if symbolic else "")
    return None


def static():
    r = subprocess.run([sys.executable, ROOT / "tools/make-icons.py", "--check"], capture_output=True, text=True)
    check(r.returncode == 0, f"make-icons.py --check: {r.stdout.strip()}{r.stderr.strip()}")

    ini = configparser.ConfigParser(interpolation=None)
    ini.optionxform = str
    ini.read(THEME / "index.theme", encoding="utf-8")
    head = ini["Icon Theme"]
    dirs = head["Directories"].split(",")
    check(head["Inherits"].split(",")[0] == "breeze", "erbt zuerst von Breeze")
    check(head.get("FollowsColorScheme") == "true", "geerbte Breeze-Symbole folgen dem Farbschema")
    check(head["Example"] == "folder", "Beispielbild folder")
    found = {str(p.relative_to(THEME).parent) for p in THEME.rglob("*.svg")}
    check(found == set(dirs) == set(ini.sections()) - {"Icon Theme"}, f"Ordner und index.theme stimmen überein: {found ^ set(dirs)}")
    for d in dirs:
        s = ini[d]
        check(s["Type"] == "Scalable" and int(s["MinSize"]) <= int(s["Size"]) <= int(s["MaxSize"]) and s.get("Context"), f"{d}: Größen und Kontext")
    check(int(ini["16/places"]["MaxSize"]) + 1 == int(ini["48/places"]["MinSize"]), "keine Lücke zwischen kleiner und großer Zeichnung")

    names = {}
    for p in sorted(THEME.rglob("*.svg")):
        names.setdefault(p.stem, []).append(p)
    for name, paths in names.items():
        groups = {p.parts[-3] for p in paths}
        check(groups in ({"16", "48"}, {"scalable"}), f"{name}: entweder klein+groß oder eine für alle Größen, nicht {groups}")
        check(len({p.parts[-2] for p in paths}) == 1, f"{name}: nur ein Kontext")

    allowed = {"svg", "defs", "linearGradient", "radialGradient", "stop", "g", "path", "rect", "ellipse"}
    for p in sorted(THEME.rglob("*.svg")):
        rel = p.relative_to(THEME)
        if p.is_symlink():
            target = str(p.readlink())
            check("/" not in target and p.exists() and not p.with_name(target).is_symlink(), f"{rel}: Alias zeigt direkt auf ein Symbol im selben Ordner")
            continue
        text = p.read_text(encoding="utf-8")
        root = ET.fromstring(text)
        used = {e.tag.split("}")[1] for e in root.iter() if isinstance(e.tag, str)}
        side = {"16": 16, "48": 48, "scalable": None}[rel.parts[0]]
        w = int(root.get("width"))
        check(used <= allowed, f"{rel}: nur Qt-sichere Elemente, nicht {used - allowed}")
        check(root.get("viewBox") == f"0 0 {w} {w}" and w in ({side} if side else {16, 48}), f"{rel}: Zeichenfläche")
        ids = re.findall(r' id="([^"]+)"', text)
        check(len(ids) == len(set(ids)) and set(re.findall(r"url\(#([^)]+)\)", text)) == set(ids), f"{rel}: Verläufe vollständig und benutzt")
        check("CC-BY-SA-4.0" in text and "href" not in text and "current-color-scheme" not in text, f"{rel}: Lizenz, keine Verweise")

    menu = set(re.findall(r'"([a-z]+(?:-[a-z]+)*)"(?=[,)])', MENU.read_text(encoding="utf-8")))
    menu &= {"folder-documents", "document-open-recent", "folder-pictures", "folder-music", "computer", "systemsettings",
             "preferences-system", "printer", "help-browser", "system-search", "system-run"}
    check(len(menu) == 10 and "preferences-system" not in menu, f"Startmenü: zehn Symbolnamen gefunden, nicht {sorted(menu)}")
    for n in sorted(menu):
        check(n in names, f"Startmenü: {n}")
    for n in PLAN + SIDEBAR + TRAY + ["text-plain", "text-x-csrc", "image-png", "audio-mpeg", "video-mp4", "application-zip"]:
        check(lookup(names, n), f"eigenes Symbol für {n}")
    for n in FOREIGN:
        check(lookup(names, n) is None, f"{n} kommt weiter aus Breeze, nicht {lookup(names, n)}")
    check(lookup(names, "network-wireless-40-locked-symbolic") == "network-wireless-40-locked", "Schloss bleibt im Infobereich erhalten")
    for n in ("system-suspend-inhibited", "system-suspend-hibernate", "network-wired-activated-locked", "folder-add"):
        check(n in names, f"{n}: eigenes Bild, sonst ginge die Bedeutung verloren")
    return names


def as_kde(text):
    """Wie KIconLoaderPrivate::processSvg: einlesen und Token für Token neu schreiben."""
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QXmlStreamReader, QXmlStreamWriter
    out = QByteArray()
    buffer = QBuffer(out)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    reader, writer = QXmlStreamReader(text), QXmlStreamWriter(buffer)
    while not reader.atEnd():
        kind = reader.readNext()
        if kind != QXmlStreamReader.TokenType.Invalid and not reader.isWhitespace() and not reader.isComment():
            writer.writeCurrentToken(reader)
    buffer.close()
    return out


def qt():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QRectF, QSize, qInstallMessageHandler
    from PySide6.QtGui import QGuiApplication, QIcon, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    messages = []
    qInstallMessageHandler(lambda mode, ctx, msg: messages.append(msg))
    app = QGuiApplication([])  # noqa: F841

    def draw(renderer, px):
        img = QImage(px, px, QImage.Format.Format_ARGB32)
        img.fill(0)
        painter = QPainter(img)
        renderer.render(painter, QRectF(0, 0, px, px))
        painter.end()
        return img

    def coverage(img):
        w, h = img.width(), img.height()
        return sum(img.pixelColor(x, y).alpha() > 60 for x in range(w) for y in range(h)) / (w * h)

    for p in sorted(THEME.rglob("*.svg")):
        if p.is_symlink():
            continue
        rel, text = p.relative_to(THEME), p.read_text(encoding="utf-8")
        messages.clear()
        px = 16 if rel.parts[0] == "16" else 32
        plain, kde = QSvgRenderer(str(p)), QSvgRenderer(as_kde(text))
        check(plain.isValid() and kde.isValid(), f"{rel}: Qt liest die Datei")
        img = draw(plain, px)
        check(0.15 < coverage(img) < 0.97, f"{rel}: sinnvoll gefüllt ({coverage(img):.0%})")
        check(img == draw(kde, px), f"{rel}: nach dem Umschreiben durch KDE unverändert")
        check(not messages, f"{rel}: Qt meldet {messages[:2]}")

    # Suche über Qts eigenen Icon-Lader (Programme ohne KDE-Plattformthema)
    QIcon.setThemeSearchPaths([str(THEME.parent)])
    QIcon.setThemeName("luna-icons")
    for name, px, source in (("folder", 16, "16/places/folder"), ("folder", 22, "16/places/folder"), ("folder", 32, "48/places/folder"),
                             ("folder", 64, "48/places/folder"), ("inode-directory", 48, "48/places/folder"),
                             ("system-run", 16, "scalable/apps/system-run"), ("battery-050", 22, "scalable/status/battery-050")):
        got = QIcon.fromTheme(name).pixmap(QSize(px, px), 1.0).toImage().convertToFormat(QImage.Format.Format_ARGB32)
        want = draw(QSvgRenderer(str(THEME / f"{source}.svg")), px)
        same = got.size() == want.size() and sum(
            abs(got.pixelColor(x, y).alpha() - want.pixelColor(x, y).alpha()) < 24
            and abs(got.pixelColor(x, y).green() - want.pixelColor(x, y).green()) < 40
            for x in range(px) for y in range(px)) > 0.97 * px * px
        check(same, f"QIcon {name} {px}px nimmt {source}")


def gtk():
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk
    theme = Gtk.IconTheme()
    theme.set_search_path([str(THEME.parent)])
    theme.set_theme_name("luna-icons")
    for name, px, part in (("folder", 16, "16/places/folder"), ("folder", 32, "48/places/folder"), ("user-trash-full", 48, "48/places/user-trash-full"),
                           ("system-shutdown", 24, "scalable/actions/system-shutdown"), ("text-x-generic", 16, "16/mimetypes/text-x-generic"),
                           ("application-zip", 32, "48/mimetypes/")):
        check(theme.has_icon(name), f"GTK 4 kennt {name}")
        info = theme.lookup_icon(name, None, px, 1, Gtk.TextDirection.LTR, 0)
        path = info.get_file().get_path() if info.get_file() else ""
        check(part in path, f"GTK 4: {name} {px}px aus {part}, nicht {path}")
    from gi.repository import GdkPixbuf
    for p in sorted(THEME.rglob("*.svg")):
        if not p.is_symlink():
            check(GdkPixbuf.Pixbuf.new_from_file_at_size(str(p), 32, 32).get_width() == 32, f"GTK lädt {p.relative_to(THEME)}")


def cache():
    tool = shutil.which("gtk-update-icon-cache") or shutil.which("gtk4-update-icon-cache")
    if not tool:
        print("  --    gtk-update-icon-cache fehlt – Prüfung übersprungen")
        return
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "luna-icons"
        shutil.copytree(THEME, copy, symlinks=True)
        r = subprocess.run([tool, "-f", str(copy)], capture_output=True, text=True)
        check(r.returncode == 0 and (copy / "icon-theme.cache").stat().st_size > 1000, f"gtk-update-icon-cache: {r.stderr.strip()}")
    check(not (THEME / "icon-theme.cache").exists(), "kein Cache im Repo (veraltete Caches verstecken neue Symbole)")


def delegate(part, module, variable):
    """Teilprüfung in diesem oder dem angegebenen Python; fehlt das Paket, wird sie übersprungen."""
    chosen = os.environ.get(variable)
    python = chosen or (sys.executable if importlib.util.find_spec(module) else None)
    if not python:
        print(f"  --    {module} fehlt – Teil „{part}“ übersprungen ({variable}=… setzen)")
        return
    if not chosen:
        # vorhanden heißt nicht brauchbar (andere Python-Version, GTK 4 fehlt); ein selbst gewähltes Python muss gehen
        probe = {"PySide6": "from PySide6 import QtGui, QtSvg",
                 "gi": "import gi; gi.require_version('Gtk', '4.0'); from gi.repository import Gtk, GdkPixbuf"}[module]
        if subprocess.run([python, "-c", probe], capture_output=True).returncode != 0:
            print(f"  --    {module} ist hier nicht benutzbar – Teil „{part}“ übersprungen ({variable}=… setzen)")
            return
    r = subprocess.run([python, __file__, part], capture_output=True, text=True)
    lines = r.stdout.splitlines()
    m = re.match(r"(\d+) (\d+)$", lines[-1]) if lines else None
    if not m:
        check(False, f"{part}: abgebrochen: {r.stderr.strip()[-400:]}")
        return
    global passed, failed
    print("\n".join(lines[:-1]), end="\n" if lines[:-1] else "")
    passed, failed = passed + int(m[1]), failed + int(m[2])


if __name__ == "__main__":
    if sys.argv[1:] in (["qt"], ["gtk"]):
        {"qt": qt, "gtk": gtk}[sys.argv[1]]()
        print(passed, failed)
    else:
        static()
        cache()
        delegate("qt", "PySide6", "QT_PYTHON")
        delegate("gtk", "gi", "GI_PYTHON")
        print(f"\nErgebnis: {passed} bestanden, {failed} fehlgeschlagen")
        sys.exit(failed > 0)
