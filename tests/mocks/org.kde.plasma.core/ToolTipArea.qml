// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-startmenu.py, kein Teil des Themes
import QtQuick

MouseArea {
    property bool active
    property string mainText
    property string subText
    hoverEnabled: true
    acceptedButtons: Qt.NoButton
}
