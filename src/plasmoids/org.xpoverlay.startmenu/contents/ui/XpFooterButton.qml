/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    Knopf im Fuß des Startmenüs (Abmelden, Ausschalten): Symbol 24 px und weißer Text.
*/
import QtQuick

Item {
    id: root

    property var entry: ({})
    property bool selected: false

    signal selectRequested()
    signal leaveRequested()
    signal activated()
    signal menuRequested(real x, real y)

    implicitWidth: image.width + 4 + label.implicitWidth + 6
    implicitHeight: 28

    Accessible.role: Accessible.Button
    Accessible.name: entry.title ?? ""
    Accessible.onPressAction: root.activated()

    Image {
        id: image
        anchors.left: parent.left
        anchors.verticalCenter: parent.verticalCenter
        width: 24
        height: 24
        source: root.entry.image ? "../images/" + root.entry.image : ""
        sourceSize: Qt.size(96, 96)
        mipmap: true
    }
    // XP hellt den Knopf unter der Maus auf
    Rectangle {
        anchors.fill: image
        radius: 3
        color: "#FFFFFF"
        opacity: mouse.pressed ? 0 : (root.selected ? 0.25 : 0)
    }
    XpLabel {
        id: label
        anchors.left: image.right
        anchors.leftMargin: 4
        anchors.verticalCenter: parent.verticalCenter
        text: root.entry.title ?? ""
        font.underline: root.selected
        color: XpTheme.headerText
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onPositionChanged: if (!root.selected) { root.selectRequested() }
        onExited: root.leaveRequested()
        onPressed: event => {
            root.selectRequested();
            if (event.button === Qt.RightButton) {
                root.menuRequested(event.x, event.y);
            }
        }
        onClicked: event => {
            if (event.button === Qt.LeftButton) {
                root.activated();
            }
        }
    }
}
