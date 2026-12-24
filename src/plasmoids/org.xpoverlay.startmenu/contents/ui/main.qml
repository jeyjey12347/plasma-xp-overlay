/*
    Abgezweigt von plasma-desktop v6.8.4, applets/kicker/main.qml.
    XP-Overlay: Änderungen markiert; Übersetzungen kommen aus Kickers Katalog.

    SPDX-FileCopyrightText: 2014-2015 Eike Hein <hein@kde.org>

    SPDX-License-Identifier: GPL-2.0-or-later
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts

import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.private.kicker as Kicker

PlasmoidItem {
    id: kicker

    signal reset
    signal modelRefreshed
    signal menuFocusChanged   // ein Untermenü hat den Fokus bekommen oder verloren

    // XP-Overlay: Das Menü ist ein eigenes Fenster (XpMenuWindow.qml). Wie bei Kickers
    // Dashboard ist der Knopf deshalb die „volle“ Darstellung, und Plasma öffnet selbst kein
    // Popup. „expanded“ ist dann immer wahr; ob das Menü offen ist, steht in menuOpen.
    property bool menuOpen: false

    // XP-Overlay: Start-Knopf in voller Leistenhöhe (die Leiste lässt dann keinen Rand)
    Plasmoid.constraintHints: Plasmoid.CanFillArea
    Plasmoid.icon: Plasmoid.configuration.icon

    // Solange das Menü offen ist, bleibt eine automatisch ausgeblendete Leiste sichtbar
    Plasmoid.status: menuOpen ? PlasmaCore.Types.RequiresAttentionStatus : PlasmaCore.Types.ActiveStatus

    switchWidth: 0
    switchHeight: 0
    activationTogglesExpanded: false
    preferredRepresentation: fullRepresentation
    compactRepresentation: null
    fullRepresentation: CompactRepresentation {
        menuWindowComponent: kicker.menuWindowComponent
        toolTipSubText: kicker.toolTipSubText
    }

    readonly property Component itemListDialogComponent: Component {
        ItemListDialog {}
    }

    readonly property Component menuWindowComponent: Component {
        XpMenuWindow {
            kickerModel: kickerModelInstance
            subMenuComponent: kicker.itemListDialogComponent
            visible: kicker.menuOpen
            onCloseRequested: kicker.menuOpen = false
        }
    }

    property Kicker.KAStatsFavoritesModel globalFavorites: rootModelInstance.favoritesModel as Kicker.KAStatsFavoritesModel
    property Kicker.SimpleFavoritesModel systemFavorites: rootModelInstance.systemFavoritesModel as Kicker.SimpleFavoritesModel

    // XP-Overlay: feste Liste statt Einstellung; der Fuß des Menüs sucht sich die Befehle heraus.
    // Kicker lässt nicht verfügbare weg und legt das Modell bei Änderungen neu an.
    onSystemFavoritesChanged: {
        if (systemFavorites) {
            systemFavorites.favorites = ["logout", "shutdown", "lock-screen", "switch-user", "save-session", "reboot", "suspend", "hibernate"];
        }
    }

    onMenuOpenChanged: {
        if (!menuOpen) {
            kicker.reset();
        }
    }

    Connections {
        target: Plasmoid
        // Meta-Taste, Tastenkürzel, Eingabe auf dem Knopf
        function onActivated() {
            kicker.menuOpen = !kicker.menuOpen;
        }
        function onContextualActionsAboutToShow() {
            kicker.menuOpen = false;
        }
    }

    KickerModel {
        id: kickerModelInstance
        visible: false
        rootModel: rootModelInstance
        runnerModel: runnerModelInstance
        appletInterface: kicker
    }

    // „Alle Programme“
    Kicker.RootModel {
        id: rootModelInstance

        autoPopulate: false

        appNameFormat: Plasmoid.configuration.appNameFormat
        flat: Plasmoid.configuration.limitDepth
        sorted: Plasmoid.configuration.alphaSort
        showSeparators: !sorted
        showRootSeparator: false
        highlightNewlyInstalledApps: Plasmoid.configuration.highlightNewlyInstalledApps
        // TODO: appletInterface property now can be ported to "applet" and have the real Applet* assigned directly
        appletInterface: kicker

        // XP-Overlay: zuletzt Benutztes und Sitzungsbefehle stehen im Menü selbst
        showAllApps: false
        showAllAppsCategorized: true
        showTopLevelItems: true
        showRecentApps: false
        showRecentDocs: false
        showRecentFolders: false
        showPowerSession: false

        Component.onCompleted: {
            (favoritesModel as Kicker.KAStatsFavoritesModel).initForClient("org.kde.plasma.kicker.favorites.instance-" + Plasmoid.id)

            if (!Plasmoid.configuration.favoritesPortedToKAstats) {
                if (favoritesModel.count < 1) {
                    (favoritesModel as Kicker.KAStatsFavoritesModel).portOldFavorites(Plasmoid.configuration.favoriteApps);
                }
                Plasmoid.configuration.favoritesPortedToKAstats = true;
            }
        }
    }

    Kicker.RunnerModel {
        id: runnerModelInstance

        appletInterface: kicker
        mergeResults: true

        favoritesModel: kicker.globalFavorites as Kicker.KAStatsFavoritesModel

        runners: {
            const results = ["krunner_services",
                             "krunner_systemsettings",
                             "krunner_sessions",
                             "krunner_powerdevil",
                             "calculator",
                             "unitconverter"];

            if (Plasmoid.configuration.useExtraRunners) {
                results.push(...Plasmoid.configuration.extraRunners);
            }

            return results;
        }
    }

    Kicker.DragHelper {
        id: dragHelper

        dragIconSize: Kirigami.Units.iconSizes.medium
    }

    Kicker.ProcessRunner {
        id: processRunner
    }

    Plasmoid.contextualActions: [
        PlasmaCore.Action {
            text: i18ndc("plasma_applet_org.kde.plasma.kicker", "@action:inmenu launches kmenuedit", "Edit Applications…")
            icon.name: "kmenuedit"
            visible: Plasmoid.immutability !== PlasmaCore.Types.SystemImmutable
            onTriggered: processRunner.runMenuEditor()
        }
    ]

    Component.onCompleted: {
        rootModelInstance.refreshed.connect(modelRefreshed);
        rootModelInstance.refresh();
    }
}
