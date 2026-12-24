// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-startmenu.py, kein Teil des Themes
import QtQml

QtObject {
    property string imagePath
    property bool fromCurrentImageSet: true
    // wie KSvg: der aktive Plasma-Stil bestimmt, welche Elemente es gibt (Test: ElementStore.ids)
    signal repaintNeeded()
    function hasElement(id) {
        return ElementStore.ids.indexOf(id) >= 0;
    }
    readonly property Connections store: Connections {
        target: ElementStore
        function onIdsChanged() { repaintNeeded(); }
    }
}
