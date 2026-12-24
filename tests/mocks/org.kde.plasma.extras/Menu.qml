// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-startmenu.py, kein Teil des Themes
import QtQml
import QtQuick

QtObject {
    enum Status { Opening, Open, Closing, Closed }
    property QtObject visualParent
    property int status: Menu.Closed
    function open(x: var, y: var): void { status = Menu.Open }
    function close(): void { status = Menu.Closed }
}
