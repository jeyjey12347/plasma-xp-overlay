// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-startmenu.py, kein Teil des Themes
import QtQuick

Item {
    property var source
    property bool animated
    property bool selected
    property bool active
    property bool roundToIconSize
    Image {
        anchors.fill: parent
        source: String(parent.source ?? "") !== "" ? "image://icon/" + parent.source : ""
        sourceSize: Qt.size(width, height)
    }
}
