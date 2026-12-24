// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-lookandfeel.py (nach kwin v6.8.4, src/tabbox/switcheritem.h), kein Teil des Themes
import QtQml

QtObject {
    default property QtObject item
    property var model
    property rect screenGeometry: Qt.rect(0, 0, 1600, 900)
    property bool visible: false
    property bool allDesktops: false
    property int currentIndex: 0
    property bool noModifierGrab: false
    property bool compositing: true
    property bool automaticallyHide: true
}
