/*
    SPDX-FileCopyrightText: 2026 plasma-xp-overlay
    SPDX-License-Identifier: GPL-2.0-or-later

    erzeugt von tools/make-lookandfeel.py, nicht von Hand bearbeiten
*/
import QtQuick
import QtQuick.Shapes

Rectangle {
    id: root

    // ksplashqml zählt hier hoch (1 bis 6); ab 6 beendet es sich selbst
    property int stage
    // Alle Maße folgen der Bildschirmhöhe
    readonly property real unit: height / 100

    color: "#5A7EDC"

    Shape {
        anchors.fill: parent
        ShapePath {
            strokeWidth: -1
            fillGradient: RadialGradient {
                centerX: root.width * 0.12; centerY: root.height * 0.2
                focalX: centerX; focalY: centerY
                centerRadius: root.height * 0.75
                GradientStop { position: 0; color: "#A6C4F7" }
                GradientStop { position: 1; color: "#5A7EDC" }
            }
            startX: 0; startY: 0
            PathLine { x: root.width; y: 0 }
            PathLine { x: root.width; y: root.height }
            PathLine { x: 0; y: root.height }
            PathLine { x: 0; y: 0 }
        }
    }

    Rectangle { id: top; width: parent.width; height: Math.round(root.unit * 13); color: "#00309C" }
    Rectangle { id: bottom; anchors.bottom: parent.bottom; width: parent.width; height: top.height; color: "#00309C" }
    Rectangle {
        anchors.top: top.bottom
        width: parent.width
        height: Math.max(2, Math.round(root.unit * 0.3))
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "#00309C" }
            GradientStop { position: 0.45; color: "#C7DDFF" }
            GradientStop { position: 1; color: "#00309C" }
        }
    }
    Rectangle {
        anchors.bottom: bottom.top
        width: parent.width
        height: Math.max(2, Math.round(root.unit * 0.3))
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "#00309C" }
            GradientStop { position: 0.45; color: "#F99736" }
            GradientStop { position: 1; color: "#00309C" }
        }
    }

    Item {
        id: content
        anchors.centerIn: parent
        width: Math.max(greeting.width, bar.width)
        height: greeting.height + root.unit * 5 + bar.height
        opacity: root.stage >= 1 ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 250 } }

        Text {
            id: greetingShadow
            x: greeting.x + Math.max(2, root.unit * 0.35)
            y: greeting.y + Math.max(2, root.unit * 0.35)
            text: greeting.text
            font: greeting.font
            color: "#2B4AA0"
        }
        Text {
            id: greeting
            anchors.horizontalCenter: parent.horizontalCenter
            text: Qt.locale().name.startsWith("de") ? "Willkommen" : "Welcome"
            textFormat: Text.PlainText
            color: "#FFFFFF"
            font.family: "Fira Sans"
            font.italic: true
            font.weight: Font.DemiBold
            font.pixelSize: Math.max(24, Math.round(root.unit * 7.5))
        }

        // Laufender Balken: drei Klötzchen wandern durch eine Rinne
        Rectangle {
            id: bar
            objectName: "bar"
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            width: Math.round(root.unit * 26)
            height: Math.max(12, Math.round(root.unit * 2))
            radius: height / 4
            color: "#00309C"
            border.width: 1
            border.color: "#C7DDFF"

            Item {
                anchors.fill: parent
                anchors.margins: 3
                clip: true

                Row {
                    id: chunks
                    readonly property real chunk: parent.height * 1.1
                    spacing: 2
                    height: parent.height
                    NumberAnimation on x {
                        from: -3 * (chunks.chunk + chunks.spacing)
                        to: bar.width
                        duration: 1800
                        loops: Animation.Infinite
                    }
                    Repeater {
                        model: 3
                        Rectangle {
                            width: chunks.chunk
                            height: chunks.height
                            radius: 1
                            gradient: Gradient {
                            GradientStop { position: 0.0; color: "#8FB4F5" }
                            GradientStop { position: 0.35; color: "#F2F8FF" }
                            GradientStop { position: 1.0; color: "#3C6AD6" }
                            }
                        }
                    }
                }
            }
        }
    }
}
