// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-startmenu.py, kein Teil des Themes
pragma Singleton
import QtQuick

QtObject {
    property font defaultFont: Qt.application.font
    property color textColor: "#000000"
    property color highlightedTextColor: "#FFFFFF"
}
