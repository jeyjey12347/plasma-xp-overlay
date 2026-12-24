/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    Eine Zeile im Startmenü: Symbol, Text (bei Internet/E-Mail mit zweiter Zeile), bei
    Untermenüs ein kleiner Pfeil. Auswahl durch Maus und Tastatur ist dieselbe (wie XP).
*/
import QtQuick

import org.kde.kirigami as Kirigami

Item {
    id: root

    property var entry: ({})
    property int iconSize: 32
    property color textColor: XpTheme.leftText
    property bool selected: false
    property bool showArrow: !!entry.children
    readonly property alias textWidth: metrics.advanceWidth

    signal selectRequested()
    signal leaveRequested()
    signal activated()
    signal menuRequested(real x, real y)

    LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
    LayoutMirroring.childrenInherit: true

    // Breite, die der Text einzeilig braucht (Links/Rechts-Spalte richten sich danach)
    readonly property real wantedWidth: icon.anchors.leftMargin + iconSize + label.anchors.leftMargin + metrics.advanceWidth + (showArrow ? 22 : 8)

    Accessible.role: Accessible.MenuItem
    Accessible.name: entry.title ?? ""
    Accessible.description: entry.subtitle ?? ""
    Accessible.onPressAction: root.activated()

    TextMetrics {
        id: metrics
        font: title.font
        text: title.text
    }

    Rectangle {
        anchors.fill: parent
        anchors.leftMargin: 4
        anchors.rightMargin: 4
        visible: root.selected
        color: XpTheme.highlight
    }

    // Immer das farbige 32er-Symbol, für 24 px verkleinert: Kirigami rundet 24 auf 22 ab,
    // und dort hat Breeze für Ordner nur einfarbige Umrisse.
    Item {
        id: icon
        anchors.left: parent.left
        anchors.leftMargin: 8
        anchors.verticalCenter: parent.verticalCenter
        width: root.iconSize
        height: root.iconSize

        Kirigami.Icon {
            anchors.centerIn: parent
            width: 32
            height: 32
            scale: root.iconSize / 32
            smooth: true
            animated: false
            source: root.entry.icon ?? ""
        }
    }

    Column {
        id: label
        anchors.left: icon.right
        anchors.leftMargin: 4
        anchors.right: parent.right
        anchors.rightMargin: root.showArrow ? 20 : 6
        anchors.verticalCenter: parent.verticalCenter

        XpLabel {
            id: title
            width: parent.width
            text: root.entry.title ?? ""
            font.bold: root.entry.bold ?? false
            color: root.selected ? XpTheme.highlightText : root.textColor
            wrapMode: Text.Wrap
            maximumLineCount: subtitle.visible ? 1 : 2
            elide: Text.ElideRight
        }
        XpLabel {
            id: subtitle
            width: parent.width
            visible: text !== ""
            text: root.entry.subtitle ?? ""
            color: root.selected ? XpTheme.highlightText : XpTheme.leftSubText
            elide: Text.ElideRight
        }
    }

    Image {
        anchors.right: parent.right
        anchors.rightMargin: 11
        anchors.verticalCenter: parent.verticalCenter
        visible: root.showArrow
        width: 4
        height: 7
        mirror: root.LayoutMirroring.enabled
        source: root.selected && Qt.colorEqual(XpTheme.highlightText, "#FFFFFF") ? "../images/arrow-selected.svg" : "../images/arrow.svg"
        sourceSize: Qt.size(16, 28)
    }

    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        // positionChanged statt entered: ein Menü, das unter der ruhenden Maus aufgeht, wählt nichts aus
        onPositionChanged: if (!root.selected) { root.selectRequested() }
        onExited: root.leaveRequested()
        onPressed: mouse => {
            root.selectRequested();
            if (mouse.button === Qt.RightButton) {
                root.menuRequested(mouse.x, mouse.y);
            }
        }
        onClicked: mouse => {
            if (mouse.button === Qt.LeftButton) {
                root.activated();
            }
        }
    }
}
