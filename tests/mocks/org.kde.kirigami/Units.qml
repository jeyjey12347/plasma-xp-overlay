// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-startmenu.py, kein Teil des Themes
pragma Singleton
import QtQml

QtObject {
    readonly property int smallSpacing: 4
    readonly property int gridUnit: 18
    readonly property QtObject iconSizes: QtObject {
        readonly property int small: 16
        readonly property int medium: 32
        readonly property int huge: 64
    }
}
