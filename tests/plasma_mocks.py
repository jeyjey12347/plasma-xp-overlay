"""Attrappen der Plasma-Module, damit tests/test-startmenu.py die echten QML-Dateien ausführen kann.

Nachgebildet ist nur, was das Startmenü benutzt; Verhalten nach plasma-workspace v6.8.4
(applets/kicker) und libplasma v6.8.4. Kein Aufruf startet ein Programm oder ändert die
Sitzung: alles landet in LOG. Reine QML-Attrappen liegen in tests/mocks/<Modul>/.
"""
import xml.etree.ElementTree as ET
from pathlib import Path

from PySide6.QtCore import Property, QAbstractListModel, QByteArray, QEnum, QModelIndex, QObject, QSize, Qt, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices, QImageReader, QPixmap
from PySide6.QtQml import (ListProperty, QmlAttached, QmlElement, QQmlPropertyMap, qmlRegisterSingletonType, qmlRegisterType)
from PySide6.QtQuick import QQuickImageProvider
from enum import Enum

MOCKS = Path(__file__).resolve().parent / "mocks"
KICKER = "org.kde.plasma.private.kicker"
LOG = []          # (Quelle, Name, Befehl, Argument)

# --- Modelle -------------------------------------------------------------------

STRINGS = ["display", "decoration", "group", "compactName", "description", "favoriteId", "url", "displayWrapped", "compactNameWrapped"]
BOOLS = ["isParent", "isSeparator", "hasChildren", "hasActionList", "disabled", "isMultilineText", "isNewlyInstalled"]
ROLES = STRINGS + BOOLS + ["actionList"]


def app(name, desktop, icon, comment="", **extra):
    return {"display": name, "decoration": icon, "description": comment, "favoriteId": "applications:" + desktop,
            "url": f"file:///usr/share/applications/{desktop}", "hasActionList": True,
            "actionList": [{"text": "Neues Fenster", "actionId": "_kicker_jumpListAction", "actionArgument": 1}], **extra}


BROWSER = app("Firefox", "firefox.desktop", "internet-web-browser", "Webbrowser")
APPS = [BROWSER,
        app("Thunderbird", "org.mozilla.Thunderbird.desktop", "internet-mail", "E-Mail"),
        app("Dolphin", "org.kde.dolphin.desktop", "system-file-manager", "Dateiverwaltung"),
        app("Konsole", "org.kde.konsole.desktop", "utilities-terminal", "Terminal"),
        app("Kate", "org.kde.kate.desktop", "kate", "Erweiterter Texteditor"),
        app("Discover", "org.kde.discover.desktop", "plasmadiscover", "Programmverwaltung"),
        app("Gwenview", "org.kde.gwenview.desktop", "gwenview", "Bildbetrachter"),
        app("Okular", "org.kde.okular.desktop", "okular", "Dokumentenbetrachter"),
        app("Spectacle", "org.kde.spectacle.desktop", "spectacle", "Bildschirmfoto"),
        app("KCalc", "org.kde.kcalc.desktop", "accessories-calculator", "Rechner"),
        app("Systemeinstellungen", "systemsettings.desktop", "systemsettings", "Systemeinstellungen"),
        app("Drucker", "kcm_printer_manager.desktop", "printer", "Drucker"),
        app("Hilfezentrum", "org.kde.khelpcenter.desktop", "help-browser", "Hilfe"),
        app("KFind", "org.kde.kfind.desktop", "system-search", "Suche")]
INSTALLED = {a["favoriteId"].split(":")[1]: a for a in APPS}


class Model(QAbstractListModel):
    countChanged = Signal()
    refreshed = Signal()
    favoritesModelChanged = Signal()
    name = "Model"

    def __init__(self, parent=None, rows=(), name=None):
        super().__init__(parent)
        self.rows = list(rows)
        self.name = name or self.name
        self._favorites = None
        self._applet = None

    def set_rows(self, rows):
        self.beginResetModel()
        self.rows = list(rows)
        self.endResetModel()
        self.countChanged.emit()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def roleNames(self):
        return {Qt.ItemDataRole.UserRole + i: QByteArray(r.encode()) for i, r in enumerate(ROLES)}

    def data(self, index, role):
        if not index.isValid() or not 0 <= index.row() < len(self.rows):
            return None
        key = ROLES[role - Qt.ItemDataRole.UserRole]
        value = self.rows[index.row()].get(key)
        if key == "url":
            return QUrl(value or "")
        if key in STRINGS:
            return value or ""
        return (value or []) if key == "actionList" else bool(value)

    count = Property(int, lambda self: len(self.rows), notify=countChanged)
    appletInterface = Property(QObject, lambda self: self._applet, lambda self, v: setattr(self, "_applet", v))

    def _set_favorites(self, value):
        self._favorites = value
        self.favoritesModelChanged.emit()

    favoritesModel = Property(QObject, lambda self: self._favorites, _set_favorites, notify=favoritesModelChanged)

    @Slot(int, str, "QVariant", result=bool)
    def trigger(self, row, action, argument):
        if not 0 <= row < len(self.rows):
            return False
        LOG.append((self.name, self.rows[row]["display"], action, argument))
        return True

    @Slot(int, result=QObject)
    def modelForRow(self, row):
        child = self.rows[row].get("model") if 0 <= row < len(self.rows) else None
        if child is not None:
            child._favorites = self._favorites
        return child

    @Slot()
    def refresh(self):
        self.refreshed.emit()


class KAStatsFavoritesModel(Model):
    name = "Favoriten"
    enabledChanged = Signal()
    enabled = Property(bool, lambda self: True, notify=enabledChanged)
    maxFavorites = Property(int, lambda self: -1, notify=enabledChanged)

    @Slot(str)
    def initForClient(self, client):
        LOG.append((self.name, client, "initForClient", None))

    @Slot("QStringList")
    def portOldFavorites(self, ids):
        self.set_rows([INSTALLED[i] for i in ids if i in INSTALLED])

    @Slot(str, result=bool)
    def isFavorite(self, ident):
        return any(r["favoriteId"] == ident for r in self.rows)

    @Slot(str)
    def addFavorite(self, ident):
        self.set_rows(self.rows + [INSTALLED[ident.split(":")[1]]])

    @Slot(str)
    def removeFavorite(self, ident):
        self.set_rows([r for r in self.rows if r["favoriteId"] != ident])


class SimpleFavoritesModel(Model):
    name = "Sitzung"
    favoritesChanged = Signal()
    KNOWN = {"logout": "Abmelden", "shutdown": "Herunterfahren", "lock-screen": "Sperren", "reboot": "Neu starten",
             "suspend": "Standby", "switch-user": "Benutzer wechseln"}

    def _set(self, ids):
        self.ids = list(ids)
        self.set_rows([{"display": self.KNOWN[i], "favoriteId": i, "decoration": "system-" + i} for i in self.ids if i in self.KNOWN])
        self.favoritesChanged.emit()

    favorites = Property("QStringList", lambda self: getattr(self, "ids", []), _set, notify=favoritesChanged)


def settable(kind, default, **extra):
    """Eigenschaft ohne weitere Wirkung, die das Menü nur setzt."""
    key = object()
    return Property(kind, lambda self: self.__dict__.get(key, default), lambda self, v: self.__dict__.__setitem__(key, v), **extra)


class RootModel(Model):
    name = "Alle Programme"
    systemFavoritesModelChanged = Signal()
    for _n in ("autoPopulate", "flat", "showSeparators", "showRootSeparator", "highlightNewlyInstalledApps", "showAllApps",
               "showAllAppsCategorized", "showTopLevelItems", "showRecentApps", "showRecentDocs", "showRecentFolders", "showPowerSession"):
        locals()[_n] = settable(bool, False)
    appNameFormat = settable(int, 0)
    sortedChanged = Signal()
    sorted = settable(bool, False, notify=sortedChanged)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._favorites = KAStatsFavoritesModel(self)
        self._system = None

    systemFavoritesModel = Property(QObject, lambda self: self._system, notify=systemFavoritesModelChanged)

    @Slot()
    def refresh(self):
        deep = Model(self, [APPS[9]], "Unterordner")
        office = Model(self, [APPS[7], APPS[4], {"display": "Weitere", "decoration": "folder-documents", "isParent": True,
                                                 "hasChildren": True, "model": deep}], "Büroprogramme")
        self.set_rows([{"display": n, "decoration": i, "isParent": True, "hasChildren": True, "model": m} for n, i, m in (
            ("Büroprogramme", "folder-documents", office), ("Grafik", "gwenview", Model(self, [APPS[6], APPS[8]], "Grafik")),
            ("Internet", "internet-web-browser", Model(self, APPS[:2], "Internet")),
            ("System", "preferences-system", Model(self, APPS[2:4] + APPS[10:11], "System")))]
            + [{"isSeparator": True, "display": ""}, APPS[13]])
        self._system = SimpleFavoritesModel(self)
        self.systemFavoritesModelChanged.emit()
        self.refreshed.emit()


class ComputerModel(Model):
    """Zeile 0: KRunner, dann die genannten installierten Programme, dann Orte (computermodel.cpp)."""
    name = "Computer"
    systemApplicationsChanged = Signal()

    def _set(self, ids):
        self.ids = list(ids)
        rows = [{"display": "KRunner anzeigen", "decoration": "plasma-search"}]
        for i in self.ids:
            if i == "preferred://browser":
                rows.append({**BROWSER, "favoriteId": i})
            elif i in INSTALLED:
                rows.append(INSTALLED[i])
        self.set_rows(rows + [{"display": "Basisordner", "decoration": "folder", "url": "file:///root", "favoriteId": "file:///root"}])
        self.systemApplicationsChanged.emit()

    systemApplications = Property("QStringList", lambda self: getattr(self, "ids", []), _set, notify=systemApplicationsChanged)


class RecentUsageModel(Model):
    @QEnum
    class IncludeUsage(Enum):
        AppsAndDocs, OnlyApps, OnlyDocs = range(3)

    @QEnum
    class Ordering(Enum):
        Recent, Popular = range(2)

    USED = [APPS[2], APPS[0], APPS[4], APPS[3]]     # Firefox steht schon oben und darf nicht doppelt kommen
    DOCS = [{"display": n, "decoration": "folder-documents", "description": "/home/test/" + n, "url": "file:///home/test/" + n}
            for n in ("Brief.odt", "Rechnung.pdf")]
    shownItemsChanged = Signal()

    def _set(self, value):
        self.shown = value
        docs = self.IncludeUsage(value) == self.IncludeUsage.OnlyDocs
        self.name = "Dokumente" if docs else "Oft benutzt"
        self.set_rows(self.DOCS if docs else self.USED)

    shownItems = Property(int, lambda self: getattr(self, "shown", 0), _set, notify=shownItemsChanged)
    ordering = settable(int, 0)


class RunnerModel(Model):
    name = "Suche"
    queryChanged = Signal()
    queryFinished = Signal()
    queryingChanged = Signal()
    mergeResults = settable(bool, False)
    runners = settable("QStringList", [])

    def __init__(self, parent=None):
        super().__init__(parent)
        self._query = ""
        self.hits = Model(self, [], "Treffer")

    def _set(self, text):
        self._query = text
        self.hits.set_rows([a for a in APPS if text and text.lower() in a["display"].lower()])
        self.set_rows([{"display": "Treffer", "model": self.hits}] if text else [])
        self.queryChanged.emit()
        self.queryFinished.emit()

    query = Property(str, lambda self: self._query, _set, notify=queryChanged)
    querying = Property(bool, lambda self: False, notify=queryingChanged)


class FunnelModel(Model):
    sourceModelChanged = Signal()
    _source = None

    def _set(self, model):
        self._source = model
        self.sourceModelChanged.emit()
        self.set_rows(model.rows if model else [])
        if model:
            self.name = model.name
            self._favorites = model._favorites

    sourceModel = Property(QObject, lambda self: self._source, _set, notify=sourceModelChanged)

    @Slot()
    def reset(self):
        pass

    @Slot(int, str, "QVariant", result=bool)
    def trigger(self, row, action, argument):
        return self._source.trigger(row, action, argument)


class DragHelper(QObject):
    dragIconSize = settable(int, 0)


class ProcessRunner(QObject):
    @Slot()
    def runMenuEditor(self):
        LOG.append(("ProcessRunner", "kmenuedit", "", None))


class KUser(QObject):
    changed = Signal()
    full = "Max Mustermann"
    face = ""
    fullName = Property(str, lambda self: KUser.full, notify=changed)
    loginName = Property(str, lambda self: "max", notify=changed)
    faceIconUrl = Property(QUrl, lambda self: QUrl(KUser.face), notify=changed)


class KCMLauncher(QObject):
    @Slot(str)
    def openSystemSettings(self, name):
        LOG.append(("Systemeinstellungen", name, "", None))


class UrlCatcher(QObject):
    @Slot(QUrl)
    def open(self, url):
        LOG.append(("URL", url.toString(), "", None))


# --- Plasmoid ------------------------------------------------------------------

class Configuration(QQmlPropertyMap):
    def __init__(self, main_xml):
        super().__init__()
        ns = "{http://www.kde.org/standards/kcfg/1.0}"
        for e in ET.parse(main_xml).getroot().iter(ns + "entry"):
            text = (e.findtext(ns + "default") or "").strip()
            kind = e.get("type")
            value = {"Bool": lambda: text == "true", "Int": lambda: int(text or 0),
                     "StringList": lambda: [s for s in text.split(",") if s]}.get(kind, lambda: text)()
            self.insert(e.get("name"), value)


class PlasmoidAttached(QObject):
    activated = Signal()
    contextualActionsAboutToShow = Signal()
    changed = Signal()
    statusChanged = Signal()
    config = None
    _status = 0

    def _set_status(self, value):
        self._status = value
        self.statusChanged.emit()

    configuration = Property(QObject, lambda self: PlasmoidAttached.config, constant=True)
    constraintHints = settable(int, 0)
    icon = settable(str, "")
    status = Property(int, lambda self: self._status, _set_status, notify=statusChanged)
    id = Property(int, lambda self: 42, constant=True)
    title = Property(str, lambda self: "Startmenü", constant=True)
    formFactor = Property(int, lambda self: 2, notify=changed)
    location = Property(int, lambda self: 4, notify=changed)
    immutability = Property(int, lambda self: 1, notify=changed)
    actions = []
    contextualActions = ListProperty(QObject, append=lambda self, a: PlasmoidAttached.actions.append(a),
                                     count=lambda self: len(PlasmoidAttached.actions), at=lambda self, i: PlasmoidAttached.actions[i],
                                     clear=lambda self: PlasmoidAttached.actions.clear())


QML_IMPORT_NAME = "org.kde.plasma.plasmoid"
QML_IMPORT_MAJOR_VERSION = 2
SHARED = {}


@QmlElement
@QmlAttached(PlasmoidAttached)
class Plasmoid(QObject):
    @QEnum
    class Hint(Enum):
        NoHint, CanFillArea = range(2)

    @staticmethod
    def qmlAttachedProperties(_type, _obj):
        return SHARED["plasmoid"]


class IconProvider(QQuickImageProvider):
    """Symbole aus $XP_TEST_ICONS (Icon-Theme-Ordner, mit „:“ getrennt, der erste gewinnt; nur für
    die Vorschau), sonst leer."""

    def __init__(self, folder):
        super().__init__(QQuickImageProvider.ImageType.Pixmap)
        self.folders = [Path(f) for f in (folder or "").split(":") if f]

    def requestPixmap(self, name, size, requested):
        want = max(requested.width(), 16)

        def distance(path):
            size = next((int(p) for p in path.parts[-3:-1] if p.isdigit()), want)     # scalable passt immer
            return size < want, abs(size - want)
        found = next((min(hits, key=distance) for f in self.folders if (hits := list(f.rglob(name + ".svg")))), None)
        if found:
            reader = QImageReader(str(found))
            reader.setScaledSize(QSize(want, want))
            return QPixmap.fromImage(reader.read())
        pixmap = QPixmap(want, want)
        pixmap.fill(Qt.GlobalColor.transparent)
        return pixmap


def install(engine, main_xml, icons=None):
    """Registriert alles; liefert das gemeinsame Plasmoid-Objekt."""
    PlasmoidAttached.config = SHARED["config"] = Configuration(main_xml)
    SHARED["plasmoid"] = PlasmoidAttached()
    for cls in (RootModel, RunnerModel, KAStatsFavoritesModel, SimpleFavoritesModel, ComputerModel, RecentUsageModel,
                FunnelModel, DragHelper, ProcessRunner):
        qmlRegisterType(cls, KICKER, 1, 0, cls.__name__)
    qmlRegisterType(KUser, "org.kde.coreaddons", 1, 0, "KUser")
    # nicht qmlRegisterSingletonInstance: danach lehnt QML jede „data“-Liste ab (PySide 6.12)
    qmlRegisterSingletonType(KCMLauncher, "org.kde.kcmutils", 1, 0, "KCMLauncher")
    for f in sorted(MOCKS.glob("*/*.qml")):
        url = QUrl.fromLocalFile(str(f))
        major = 2 if f.parent.name == "org.kde.plasma.plasmoid" else 1
        register = qmlRegisterSingletonType if "pragma Singleton" in f.read_text() else qmlRegisterType
        register(url, f.parent.name, major, 0, f.stem)
    SHARED["icons"] = IconProvider(icons)
    engine.addImageProvider("icon", SHARED["icons"])
    fill = "(s, a) => a.reduce((t, v, i) => String(t).replace('%' + (i + 1), v), s)"
    engine.globalObject().setProperty("i18nd", engine.evaluate(f"(d, s, ...a) => ({fill})(s, a)"))
    engine.globalObject().setProperty("i18ndc", engine.evaluate(f"(d, c, s, ...a) => ({fill})(s, a)"))
    SHARED["urls"] = UrlCatcher()
    for scheme in ("file", "http", "https"):
        QDesktopServices.setUrlHandler(scheme, SHARED["urls"], "open")
    return SHARED["plasmoid"]
