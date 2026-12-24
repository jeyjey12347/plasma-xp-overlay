// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-startmenu.py, kein Teil des Themes
import QtQml

QtObject {
    property string text
    property var icon
    property bool checkable
    property bool checked
    property bool separator
    property bool enabled: true
    property bool section
    readonly property QtObject action: QtObject {}
    signal clicked()
}
