/*
    SPDX-FileCopyrightText: 2013-2014 Eike Hein <hein@kde.org>

    SPDX-License-Identifier: GPL-2.0-or-later

    XP-Overlay (Abzweig von plasma-desktop v6.8.4): weiße Fläche mit Rand wie ein XP-Menü; das Schließen regelt XpMenuWindow.qml.
*/
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Window

import org.kde.plasma.components as PlasmaComponents3
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.private.kicker as Kicker

Kicker.SubMenu {
    id: itemDialog

    property alias model: funnelModel.sourceModel

    property int index: -1
    property bool aboutToBeDestroyed: false

    property alias mainSearchField: itemListView.mainSearchField

    signal interactionConcluded

    visible: false
    backgroundHints: PlasmaCore.Dialog.NoBackground
    onActiveChanged: kicker.menuFocusChanged()
    location: PlasmaCore.Types.Floating
    offset: 0 // slightly overlap submenu to match QtWidgets menu behavior
    LayoutMirroring.enabled: dialogMirrored
    LayoutMirroring.childrenInherit: true

    onWindowDeactivated: {
        if (!aboutToBeDestroyed) {
            interactionConcluded()
        }
    }

    mainItem: ItemListView {
        id: itemListView

        // XP: weiße Fläche mit 1 px Rand
        topPadding: 3
        bottomPadding: 3
        leftPadding: 3 + (mirrored ? scrollBarWidth : 0)
        rightPadding: 3 + (mirrored ? 0 : scrollBarWidth)
        readonly property real scrollBarWidth: PlasmaComponents3.ScrollBar.vertical.visible ? PlasmaComponents3.ScrollBar.vertical.width : 0
        background: Rectangle {
            color: XpTheme.menuBackground
            border.width: 1
            border.color: XpTheme.menuBorder
        }

        // nicht höher als der Bildschirm; der Rest ist mit dem Mausrad erreichbar
        height: itemDialog.Screen.height > 0 ? Math.min(implicitHeight, itemDialog.Screen.height) : implicitHeight
        width: Math.min(Math.max(Layout.minimumWidth, implicitWidth), Layout.maximumWidth)

        hoverEnabled: !hoverBlock.enabled
        iconsEnabled: true
        // force tooltip for recent files - the path is relevant no matter the display setting
        showDescriptionInTooltip: (funnelModel.sourceModel as Kicker.RecentUsageModel)?.shownItems === Kicker.RecentUsageModel.OnlyDocs

        dialog: itemDialog

        model: funnelModel

        onInteractionConcluded: itemDialog.interactionConcluded()

        Kicker.FunnelModel {
            id: funnelModel

            Component.onCompleted: {
                kicker.reset.connect(funnelModel.reset);
            }

            onCountChanged: {
                if (sourceModel && count === 0) {
                    itemDialog.delayedDestroy();
                }
            }

            onSourceModelChanged: {
                hoverBlock.reset()
                itemListView.currentIndex = -1;
                itemListView.resetDelegateSizing();
            }
        }

        HoverBlocker {
            id: hoverBlock
            anchors.fill: parent
            z: 10
        }
    }

    function delayedDestroy() {
        aboutToBeDestroyed = true;

        Qt.callLater(() => itemDialog.destroy());
    }
}
