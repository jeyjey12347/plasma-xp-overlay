// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-startmenu.py, kein Teil des Themes
import QtQuick
import QtQuick.Window

Window {
    id: dialog
    enum BackgroundHints { NoBackground, StandardBackground, SolidBackground }
    enum WindowType { Normal, AppletPopup = 13 }
    property Item mainItem
    property Item visualParent
    property int backgroundHints: Dialog.StandardBackground
    property int type: Dialog.Normal
    property int location
    property bool hideOnWindowDeactivate: false
    signal windowDeactivated()

    flags: Qt.FramelessWindowHint
    color: "transparent"
    width: mainItem ? mainItem.width : 0
    height: mainItem ? mainItem.height : 0
    onMainItemChanged: if (mainItem) { mainItem.parent = contentItem }
}
