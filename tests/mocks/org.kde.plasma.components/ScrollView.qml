// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-startmenu.py, kein Teil des Themes
import QtQuick.Controls.Basic as C

// Innenabstände und Leiste wie in libplasma v6.8.4: einzeln gesetzt, "padding" wirkt also nicht
C.ScrollView {
    id: view
    leftPadding: mirrored && C.ScrollBar.vertical.visible ? C.ScrollBar.vertical.width : 0
    rightPadding: !mirrored && C.ScrollBar.vertical.visible ? C.ScrollBar.vertical.width : 0
    bottomPadding: 0
    C.ScrollBar.vertical: ScrollBar {
        parent: view
        x: view.mirrored ? 0 : view.width - width
        y: view.topPadding
        height: view.availableHeight
    }
}
