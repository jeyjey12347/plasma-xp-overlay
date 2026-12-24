/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    Waagerechte Trennlinie, die zu beiden Seiten ausläuft.
*/
import QtQuick

Item {
    id: root

    property color color: XpTheme.leftSeparator
    property real plateau: 0   // Anteil der Mitte, der voll deckt (0 = nur ein Punkt)

    implicitHeight: 8

    Rectangle {
        anchors.verticalCenter: parent.verticalCenter
        x: Math.round(parent.width * 0.08)
        width: parent.width - 2 * x
        height: 1
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: 0.5 - root.plateau / 2; color: root.color }
            GradientStop { position: 0.5 + root.plateau / 2; color: root.color }
            GradientStop { position: 1; color: "transparent" }
        }
    }
}
