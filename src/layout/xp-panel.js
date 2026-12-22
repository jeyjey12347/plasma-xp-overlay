// SPDX-License-Identifier: GPL-2.0-or-later
// XP-Taskleiste für Plasma 6 (Skript-API von plasmashell, geprüft an plasma-workspace v6.8.4,
// shell/scripting/panel.h). Wird von scripts/apply-layout.sh ausgeführt; der Kopf mit
// "var replacePanels = …" wird dort vorangestellt. Später auch Teil des Look-and-Feel-Pakets.
//
// Reihenfolge wie im Plan (6.8): Startmenü → Schnellstart → Fensterliste → Systemabschnitt → Uhr.
// Eigene Teile (von install.sh installiert), sonst Plasmas eigene:
//   Leiste    org.xpoverlay.panel     (bündiger Start-Knopf, heller Systemabschnitt) – sonst org.kde.panel
//   Startmenü org.xpoverlay.startmenu (grüner Start-Knopf; Menü noch wie Kicker)    – sonst Kickoff

if (typeof replacePanels === "undefined") {
    var replacePanels = false;
}

function known(plugin) {
    return knownWidgetTypes.indexOf(plugin) !== -1;
}

function addIfKnown(panel, plugin) {
    if (knownWidgetTypes.indexOf(plugin) === -1) {
        print("HINWEIS: Widget " + plugin + " ist nicht installiert – übersprungen.");
        return null;
    }
    return panel.addWidget(plugin);
}

// Schnellstart speichert Dateipfade (kdeplasma-addons v6.8.4, quicklaunch_p.cpp: url.isLocalFile())
function desktopFileUrl(storageId) {
    var dirs = [userDataPath("data", "applications"), "/usr/local/share/applications", "/usr/share/applications"];
    for (var i = 0; i < dirs.length; ++i) {
        var path = dirs[i] + "/" + storageId;
        if (fileExists(path)) {
            return "file://" + path;
        }
    }
    return null;
}

var existing = panels();
var bottomTaken = existing.some(function (p) { return p.location === "bottom"; });
if (bottomTaken && !replacePanels) {
    print("FEHLER: Am unteren Rand ist schon eine Leiste. Mit --replace werden vorhandene Leisten ersetzt.");
} else {
    if (replacePanels) {
        existing.forEach(function (p) { p.remove(); });
    }

    var panel;
    if (known("org.xpoverlay.panel")) {
        panel = new Panel("org.xpoverlay.panel");
    } else {
        print("HINWEIS: org.xpoverlay.panel fehlt (install.sh noch nicht gelaufen?) – Plasmas Standardleiste.");
        panel = new Panel;
    }
    panel.location = "bottom";
    panel.height = 30;          // logische Pixel, bei 120 % also 36 Bildpunkte
    panel.floating = false;     // XP: Leiste liegt am Rand an
    panel.opacity = "opaque";   // deckend → Plasma nimmt solid/widgets/panel-background
    panel.lengthMode = "fill";
    panel.hiding = "none";

    if (known("org.xpoverlay.startmenu")) {
        panel.addWidget("org.xpoverlay.startmenu");
    } else {
        print("HINWEIS: org.xpoverlay.startmenu fehlt – vorläufig Kickoff.");
        addIfKnown(panel, "org.kde.plasma.kickoff");
    }

    // Schnellstart: Dateimanager und Standard-Browser, sofern vorhanden
    var quick = addIfKnown(panel, "org.kde.plasma.quicklaunch");
    if (quick) {
        var urls = [];
        var ids = ["org.kde.dolphin.desktop", defaultApplication("browser", true)];
        ids.forEach(function (id) {
            var url = id ? desktopFileUrl(id) : null;
            if (url && urls.indexOf(url) === -1) {
                urls.push(url);
            }
        });
        quick.currentConfigGroup = ["General"];
        quick.writeConfig("launcherUrls", urls);
    } else {
        print("HINWEIS: Schnellstart braucht das Paket kdeplasma-addons.");
    }

    // Fensterliste mit Text (wie XP), keine angehefteten Programme – dafür ist der Schnellstart da
    var tasks = addIfKnown(panel, "org.kde.plasma.taskmanager");
    if (tasks) {
        tasks.currentConfigGroup = ["General"];
        tasks.writeConfig("launchers", []);
    }

    addIfKnown(panel, "org.kde.plasma.systemtray");

    var clock = addIfKnown(panel, "org.kde.plasma.digitalclock");
    if (clock) {
        clock.currentConfigGroup = ["Appearance"];
        clock.writeConfig("showDate", false);   // XP zeigte nur die Uhrzeit
    }
    print("OK: XP-Taskleiste angelegt.");
}
