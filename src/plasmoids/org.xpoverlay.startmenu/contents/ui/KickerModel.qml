/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    Adapter zu Kickers Datenmodellen (org.kde.plasma.private.kicker, plasma-workspace v6.8.4).
    Nur diese Datei und main.qml kennen die Modelle; das Menü bekommt fertige Listen aus
    Einträgen { title, subtitle, icon, id, url, source, row, model, run, children }.
    Ändert sich die Schnittstelle nach einem Plasma-Update, ist hier die Stelle zum Anpassen.
*/
pragma ComponentBehavior: Bound

import QtCore
import QtQml
import QtQuick

import org.kde.plasma.plasmoid
import org.kde.plasma.private.kicker as Kicker

Item {
    id: root

    required property Kicker.RootModel rootModel
    required property Kicker.RunnerModel runnerModel
    property QtObject appletInterface

    // Ergebnis: Listen für das Menü
    property var pinned: []      // Internet, E-Mail, angeheftete Programme
    property var frequent: []    // oft benutzte Programme
    property var places: []      // rechte Spalte; null = Trennlinie
    property var session: []     // Fuß: Abmelden, Ausschalten

    readonly property bool german: (Qt.locale().uiLanguages[0] ?? Qt.locale().name).startsWith("de")

    // Eigene Texte (XP-Bezeichnungen gibt es in Kickers Übersetzungskatalog nicht)
    function tr(de: string, en: string): string {
        return german ? de : en;
    }

    // Programme, die das Menü an festen Stellen sucht; nicht installierte lässt Kicker weg
    readonly property list<string> printerApps: ["kcm_printer_manager.desktop", "system-config-printer.desktop"]
    readonly property list<string> helpApps: ["org.kde.khelpcenter.desktop", "org.kde.Help.desktop", "org.kde.plasma-welcome.desktop"]
    readonly property list<string> findApps: ["org.kde.kfind.desktop"]
    // Füllt die linke Spalte auf, solange noch kaum Programme benutzt wurden (wie bei einem neuen XP)
    readonly property list<string> fillApps: ["org.kde.dolphin.desktop", "org.kde.konsole.desktop", "org.kde.kate.desktop",
        "org.kde.discover.desktop", "org.kde.gwenview.desktop", "org.kde.okular.desktop", "org.kde.spectacle.desktop", "org.kde.kcalc.desktop"]

    // Vergleichsschlüssel: Dateiname der .desktop-Datei. Kicker liefert je nach Modell
    // "applications:x.desktop", "x.desktop", "preferred://browser" oder nur die Datei-URL.
    function key(entry: var): string {
        const url = String(entry.url ?? "");
        if (url.endsWith(".desktop")) {
            return decodeURIComponent(url.slice(url.lastIndexOf("/") + 1));
        }
        return String(entry.id ?? "").replace(/^applications:/, "");
    }

    component ModelRow: QtObject {
        required property int index
        required property var model
        readonly property string title: model.display ?? ""
        onTitleChanged: root.scheduleRefresh()
    }

    component Reader: Instantiator {
        delegate: ModelRow {}
        onObjectAdded: root.scheduleRefresh()
        onObjectRemoved: root.scheduleRefresh()
        function entries(): var {
            const list = [];
            for (let i = 0; i < count; ++i) {
                const row = objectAt(i) as ModelRow;
                if (row && row.title !== "") {
                    list.push({
                        title: row.title, subtitle: "", icon: row.model.decoration ?? "", id: row.model.favoriteId ?? "",
                        url: row.model.url ?? "", source: model, row: row.index, model: row.model
                    });
                }
            }
            return list;
        }
    }

    // Zeile 0 öffnet KRunner („Ausführen“), dann folgen die genannten Programme, dann Orte
    // (die nutzen wir nicht). Bewusst dieses Modell statt eines losen SimpleFavoritesModel:
    // dessen Einträge fragen ihr übergeordnetes Kicker-Modell ab (appentry.cpp, rootModel()).
    Kicker.ComputerModel {
        id: appsModel
        appletInterface: root.appletInterface
        systemApplications: ["preferred://browser", ...Plasmoid.configuration.mailApps, "systemsettings.desktop",
            ...root.printerApps, ...root.helpApps, ...root.findApps, ...root.fillApps]
    }
    Kicker.RecentUsageModel {
        id: usageModel
        shownItems: Kicker.RecentUsageModel.OnlyApps
        ordering: Kicker.RecentUsageModel.Popular
    }
    Kicker.RecentUsageModel {
        id: documentsModel
        shownItems: Kicker.RecentUsageModel.OnlyDocs
        ordering: Kicker.RecentUsageModel.Recent
    }

    Reader { id: apps; model: appsModel }
    Reader { id: usage; model: usageModel }
    Reader { id: favorites; model: root.rootModel.favoritesModel }
    Reader { id: system; model: root.rootModel.systemFavoritesModel }

    Connections {
        target: Plasmoid.configuration
        function onShowInternetChanged() { root.scheduleRefresh() }
        function onShowEmailChanged() { root.scheduleRefresh() }
        function onFrequentCountChanged() { root.scheduleRefresh() }
    }

    function scheduleRefresh() {
        Qt.callLater(root.refresh);
    }

    function openFolder(location: var): var {
        return () => Qt.openUrlExternally(StandardPaths.writableLocation(location));
    }

    function refresh() {
        const known = apps.entries();
        const find = ids => known.find(e => ids.includes(e.id) || ids.includes(root.key(e)));
        const run = known.length && known[0].id === "" && String(known[0].url) === "" ? known[0] : null;

        // links oben
        const used = [];
        const top = [];
        const browser = known.find(e => e.id === "preferred://browser");
        if (browser && Plasmoid.configuration.showInternet) {
            top.push(Object.assign({}, browser, { title: root.tr("Internet", "Internet"), subtitle: browser.title, bold: true }));
            used.push(root.key(browser));
        }
        // in der Reihenfolge der Einstellung, nicht in der des Modells
        const mail = Plasmoid.configuration.mailApps.map(id => find([id])).find(e => e);
        if (mail && Plasmoid.configuration.showEmail) {
            top.push(Object.assign({}, mail, { title: root.tr("E-Mail", "E-mail"), subtitle: mail.title, bold: true }));
            used.push(root.key(mail));
        }
        for (const e of favorites.entries()) {
            if (!used.includes(root.key(e)) && e.id !== "preferred://browser") {
                top.push(Object.assign(e, { bold: true }));
                used.push(root.key(e));
            }
        }
        root.pinned = top;

        // links unten
        const often = [];
        const fill = root.fillApps.map(id => find([id])).filter(e => e);
        for (const e of [...usage.entries(), ...fill]) {
            if (often.length < Plasmoid.configuration.frequentCount && !used.includes(root.key(e))) {
                often.push(e);
                used.push(root.key(e));
            }
        }
        root.frequent = often;

        // rechts, Reihenfolge und Namen wie im deutschen bzw. englischen XP
        const settings = find(["systemsettings.desktop"]);
        const printer = root.printerApps.map(id => find([id])).find(e => e);
        const help = root.helpApps.map(id => find([id])).find(e => e);
        const search = find(root.findApps) ?? run;
        const named = (entry, title, icon) => entry ? Object.assign({}, entry, { title, icon, plain: true }) : undefined;
        root.places = [
            { title: tr("Eigene Dateien", "My Documents"), icon: "folder-documents", bold: true, run: openFolder(StandardPaths.DocumentsLocation) },
            documentsModel.count > 0
                ? { title: tr("Zuletzt verwendete Dokumente", "My Recent Documents"), icon: "document-open-recent", bold: true, children: documentsModel }
                : undefined,
            { title: tr("Eigene Bilder", "My Pictures"), icon: "folder-pictures", bold: true, run: openFolder(StandardPaths.PicturesLocation) },
            { title: tr("Eigene Musik", "My Music"), icon: "folder-music", bold: true, run: openFolder(StandardPaths.MusicLocation) },
            { title: tr("Arbeitsplatz", "My Computer"), icon: "computer", bold: true, run: () => Qt.openUrlExternally("file:///") },
            null,
            named(settings, tr("Systemsteuerung", "Control Panel"), "preferences-system"),
            named(printer, tr("Drucker und Faxgeräte", "Printers and Faxes"), "printer"),
            null,
            named(help, tr("Hilfe und Support", "Help and Support"), "help-browser"),
            named(search, tr("Suchen", "Search"), "system-search"),
            named(run, tr("Ausführen...", "Run..."), "system-run")
        ].filter(e => e !== undefined)
         .filter((e, i, list) => e !== null || (i > 0 && i < list.length - 1 && list[i - 1] !== null));   // keine leeren Gruppen

        // Fuß
        const actions = system.entries();
        const byId = id => actions.find(e => e.id === id);
        const logout = byId("logout");
        const shutdown = byId("shutdown");
        const extra = ids => ids.map(byId).filter(e => e).map(e => ({ text: e.title, icon: e.icon, actionId: "session", actionArgument: e }));
        root.session = [
            logout ? Object.assign({}, logout, { title: tr("Abmelden", "Log Off"), image: "logoff.svg",
                actions: extra(["lock-screen", "switch-user", "save-session"]) }) : undefined,
            shutdown ? Object.assign({}, shutdown, { title: tr("Computer ausschalten", "Turn Off Computer"), image: "shutdown.svg",
                actions: extra(["reboot", "suspend", "hibernate"]) }) : undefined
        ].filter(e => e !== undefined);
    }

    // true = Menü schließen
    function trigger(entry: var): bool {
        if (entry.run) {
            entry.run();
        } else if (entry.source) {
            entry.source.trigger(entry.row, "", null);
        } else {
            return false;
        }
        return true;
    }

    // Für ActionMenu: Zusatzbefehle im Fuß (Neustart, Ruhezustand …)
    readonly property QtObject sessionActions: QtObject {
        function trigger(row: int, actionId: string, argument: var): bool {
            return root.trigger(argument);
        }
    }

    Component.onCompleted: refresh()
}
