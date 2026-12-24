// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-startmenu.py, kein Teil des Themes
import QtQuick.Controls.Basic as C

C.ScrollBar {
    visible: policy === C.ScrollBar.AlwaysOn || (policy === C.ScrollBar.AsNeeded && size > 0 && size < 1)
}
