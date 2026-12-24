// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-startmenu.py, kein Teil des Themes
import QtQuick

// Erzeugt wie Plasma die „volle“ Darstellung, wenn sie die bevorzugte ist
Item {
    id: item
    property real switchWidth
    property real switchHeight
    property bool activationTogglesExpanded: true
    property bool expanded: true
    property Component preferredRepresentation
    property Component compactRepresentation
    property Component fullRepresentation
    property string toolTipSubText
    readonly property Item button: loader.item
    width: 98
    height: 30
    Loader {
        id: loader
        anchors.fill: parent
        sourceComponent: item.preferredRepresentation
    }
}
