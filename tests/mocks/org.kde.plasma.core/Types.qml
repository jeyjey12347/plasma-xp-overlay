// SPDX-License-Identifier: GPL-2.0-or-later
// Attrappe für tests/test-startmenu.py, kein Teil des Themes
import QtQml

QtObject {
    enum FormFactor { Planar, MediaCenter, Horizontal, Vertical }
    enum Location { Floating, Desktop, FullScreen, TopEdge, BottomEdge, LeftEdge, RightEdge }
    enum ItemStatus { UnknownStatus, PassiveStatus, ActiveStatus, NeedsAttentionStatus, RequiresAttentionStatus }
    enum ImmutabilityType { Mutable = 1, UserImmutable = 2, SystemImmutable = 4 }
}
