/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    Fenster des Startmenüs. Eigener PlasmaCore.Dialog ohne Hintergrund statt Plasmas normalem
    Popup, weil dessen Rahmen und Innenabstand nicht zu XP passen (docs/DECISIONS.md, Phase 5).
    Geprüft an libplasma v6.8.4 (src/plasmaquick/dialog.cpp).
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Window

import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

PlasmaCore.Dialog {
    id: root

    required property KickerModel kickerModel
    required property Component subMenuComponent

    signal closeRequested()

    objectName: "popupWindow"
    backgroundHints: PlasmaCore.Dialog.NoBackground
    type: PlasmaCore.Dialog.AppletPopup
    location: Plasmoid.location
    // Selbst geregelt: Dialog kennt sonst den Fokuswechsel vom Untermenü nach draußen nicht
    hideOnWindowDeactivate: false

    function menuIsActive(): bool {
        if (root.active || ActionMenu.opened) {
            return true;
        }
        for (let d = menu.childDialog; d; d = d.mainItem?.childDialog ?? null) {
            if (d.active) {
                return true;
            }
        }
        return false;
    }

    function checkFocusSoon(): void {
        focusTimer.restart();
    }

    onActiveChanged: checkFocusSoon()
    onVisibleChanged: {
        if (visible) {
            kickerModel.scheduleRefresh();
            menu.reset();
            requestActivate();
        } else {
            focusTimer.stop();
            menu.reset();
            root.closeRequested();
        }
    }

    property Timer focusTimer: Timer {
        interval: 100
        onTriggered: {
            if (root.visible && !root.menuIsActive()) {
                root.closeRequested();
            }
        }
    }

    property Connections subMenuWatcher: Connections {
        target: kicker
        function onMenuFocusChanged() { root.checkFocusSoon() }
    }

    property Connections actionMenuWatcher: Connections {
        target: ActionMenu
        function onClosed() { root.checkFocusSoon() }
    }

    mainItem: XpMenu {
        id: menu
        kickerModel: root.kickerModel
        subMenuComponent: root.subMenuComponent
        // Wayland nennt keine Fläche ohne Leisten, deshalb Bildschirm minus Knopfhöhe
        maximumHeight: root.Screen.height > 0 ? root.Screen.height - (root.visualParent?.height ?? 0) : 10000
        onInteractionConcluded: root.closeRequested()
        onFocusRequested: if (root.visible) { root.requestActivate() }
    }
}
